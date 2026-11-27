"""T8 and T9: the request store's shape, statuses, refusals and the queue's
order."""

from __future__ import annotations

import pytest

from .test_cycles_support import request_row
from vsdd.state import artifacts, cycles, requests
from vsdd.state.store import StoreCorrupt, StoreRefused


def test_t8_request_shape_statuses_and_rows(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    with request_row(with_d3=False):
        # The accepted same input first, then the refusal rows of 5.1.
        record = requests.request_new(root, title="Add search", body="Customers search.")
        assert record["id"] == "CR-001"
        assert record["status"] == "queued"
        # 3.2's keys, every key always.
        assert set(record) == {
            "id", "title", "status", "received", "cycle", "amendment",
            "decision", "spike", "kind", "body", "rel",
        }
        assert record["rel"] == ".factory/requests/CR-001.md"
        assert record["kind"] == "change"

        # bad_title: accepted 120 characters, refused 121 and a control one.
        requests.request_new(root, title="x" * 120, body="b")
        with pytest.raises(StoreRefused) as exc:
            requests.request_new(root, title="x" * 121, body="b")
        assert exc.value.code == "bad_title"
        with pytest.raises(StoreRefused) as exc:
            requests.request_new(root, title="bad\nnewline", body="b")
        assert exc.value.code == "bad_title"
        # Separator characters beyond the bare ord list: U+0085 (Cc), U+2028
        # (Zl) and U+2029 (Zp). The old code wrote them; the file then failed
        # to read back and poisoned every later list. Nothing is written.
        for separator in ("x\u2028y", "x\u2029y", "x\u0085y"):
            with pytest.raises(StoreRefused) as exc:
                requests.request_new(root, title=separator, body="b")
            assert exc.value.code == "bad_title", separator
        following = requests.request_new(root, title="after", body="b")
        assert following["id"] == "CR-003"  # the refused titles left no files
        with pytest.raises(StoreRefused) as exc:
            requests.request_new(root, title="", body="b")
        assert exc.value.code == "bad_title"
        with pytest.raises(StoreRefused) as exc:
            requests.request_new(root, title="ok", body="   ")
        assert exc.value.code == "empty_request"

        # Titles with colons, hashes and quotes read back equal.
        spiky = 'Search: "fast" #1'
        titled = requests.request_new(root, title=spiky, body="b")
        assert titled["title"] == spiky

        # A body over the cap refuses over_cap: the cap is the row's.
        cap = artifacts.registry().kinds["change-request"].max_bytes
        with pytest.raises(StoreRefused) as exc:
            requests.request_new(root, title="fat", body="x" * (cap + 100))
        assert exc.value.code == "over_cap"

        # The status table of 5.2: queued to active needs the cycle.
        with pytest.raises(StoreRefused) as exc:
            requests.request_set(root, "CR-001", status="active")
        assert exc.value.code == "cycle_required"
        moved = requests.request_set(root, "CR-001", status="active", cycle="product-1")
        assert moved["status"] == "active" and moved["cycle"] == "product-1"
        # The round trip is exact: a transition never adds a separator, so
        # the body reads back equal after two writes and no blank-line run
        # grows in the file.
        body_after_one = moved["body"]
        # The same status again is a no-op.
        same = requests.request_set(root, "CR-001", status="active", cycle="product-1")
        assert same["status"] == "active"
        done = requests.request_set(root, "CR-001", status="done")
        assert done["status"] == "done"
        assert done["body"] == body_after_one
        text = (root / ".factory" / "requests" / "CR-001.md").read_text(encoding="utf-8")
        assert "\n\n\n\n" not in text, text
        with pytest.raises(StoreRefused) as exc:
            requests.request_set(root, "CR-001", status="active", cycle="product-1")
        assert exc.value.code == "bad_transition"
        with pytest.raises(StoreRefused) as exc:
            requests.request_set(root, "CR-999", status="dropped")
        assert exc.value.code == "unknown"

        # Request ids of 5.1: unsafe_id for a bad shape.
        for bad in ("CR-01", "cr-001", "CR-001/../x"):
            with pytest.raises(StoreRefused) as exc:
                requests.request_path(root, bad)
            assert exc.value.code == "unsafe_id"
        assert requests.request_path(root, "CR-007").name == "CR-007.md"

        # A file that does not parse is never skipped by a list.
        (root / ".factory" / "requests" / "CR-002.md").write_text("---\nnope\n", encoding="utf-8")
        with pytest.raises(StoreCorrupt):
            requests.requests_list(root)

        # Two processes mint two ids.
        del record, moved, same, titled


def test_t8_cap_leaves_room_for_the_transitions(tmp_path, monkeypatch):
    """One rule for every write of a request file (WR-cycles-C2-1): the cap
    is measured where the request is first accepted, against the largest
    file any later transition writes — the longest status word and, while
    the cycle is empty, a cycle id of ``cycles.CYCLE_ID_MAX`` characters.
    The boundary is exact: a queued file one byte nearer the cap than the
    measure allows is refused; one byte inside it survives the opening, the
    activation and the close. Break: keeping any room for the id but
    ``cycles.CYCLE_ID_MAX`` (nine, say)."""
    from .state_fixtures import make_project

    root = make_project(tmp_path)
    cap = artifacts.registry().kinds["change-request"].max_bytes

    # The id predicate admits an id of exactly CYCLE_ID_MAX characters and
    # nothing longer.
    wide_id = "a" * cycles.CYCLE_ID_MAX
    assert cycles.CYCLE_ID_RE.fullmatch(wide_id)
    assert not cycles.CYCLE_ID_RE.fullmatch(wide_id + "a")

    # The one-character body calibrates the frontmatter's size; a longer
    # single body adds its folded length (1,000-character pieces, D3).
    seed = requests.request_new(root, title="seed", body="x")
    one = (root / ".factory" / "requests" / f"{seed['id']}.md").stat().st_size

    def folded(length: int) -> int:
        if length <= 1000:
            return length
        return length + -(-length // 1000) - 1

    def queued_size(length: int) -> int:
        return one - 1 + folded(length)

    def body_of_size(size: int) -> str:
        length = size - (one - 1)
        while queued_size(length) > size:
            length -= 1
        assert queued_size(length) == size
        return "x" * length

    # The exact edge: a queued file of cap-40 bytes widens to cap+1 as its
    # transitions write it — the longest status word is one character longer
    # than `queued` and a widest id adds CYCLE_ID_MAX characters — so it is
    # refused over_cap, nothing written; the next mint takes the same
    # number again.
    with pytest.raises(StoreRefused) as exc:
        requests.request_new(root, title="edge", body=body_of_size(cap - 40))
    assert exc.value.code == "over_cap"
    assert [p.name for p in (root / ".factory" / "requests").glob("*.md")] == [
        f"{seed['id']}.md"
    ]

    # One byte further from the cap: accepted. The opening's activation
    # with the widest id and the close's `done` both fit under the cap.
    record = requests.request_new(root, title="wide", body=body_of_size(cap - 41))
    assert record["id"] == "CR-002"
    wide = cycles.cycle_open(
        root, kind="hotfix", title="Wide", request=record["id"], id=wide_id
    )
    assert wide["id"] == wide_id
    assert requests.request_read(root, record["id"])["status"] == "active"
    active_path = root / ".factory" / "requests" / f"{record['id']}.md"
    assert active_path.stat().st_size == cap - 1, active_path.stat().st_size
    closed = cycles.cycle_close(root, wide_id, version="1.0.0")
    assert closed["state"] == "closed"
    assert requests.request_read(root, record["id"])["status"] == "done"


def test_t8_set_critical_section(tmp_path):
    """The read, the transition-table walk and the write of ``request_set``
    are one critical section: a call that waits for the lock walks the table
    against what it re-reads under the lock, never against a read taken
    before the lock (WR-cycles-8)."""
    import threading
    import time

    root = tmp_path / "proj"
    root.mkdir()
    with request_row(with_d3=False):
        from vsdd.state.store import locked

        target = requests.request_new(root, title="race", body="race work")
        requests.request_set(root, target["id"], status="active", cycle="product-1")

        held = threading.Event()
        go_drop = threading.Event()
        release = threading.Event()

        def hold():
            with locked(root, "flush.lock", wait=20.0):
                held.set()
                go_drop.wait(20.0)
                # Under the re-entrant lock the holder drops the request.
                requests.request_set(root, target["id"], status="dropped")
                release.set()

        holder = threading.Thread(target=hold)
        holder.start()
        assert held.wait(10.0), "the holder never took the lock"

        outcome = {}

        def racer():
            try:
                requests.request_set(root, target["id"], status="active", cycle="product-1")
                outcome["code"] = "ok"
            except StoreRefused as exc:
                outcome["code"] = exc.code

        racer_thread = threading.Thread(target=racer)
        racer_thread.start()
        # A read taken before the lock (the broken shape) happens here, so it
        # is guaranteed to precede the drop.
        time.sleep(0.2)
        go_drop.set()
        release.wait(20.0)
        holder.join()
        racer_thread.join()
        # Active over dropped is no transition the table allows: the blocked
        # call refuses bad_transition, and the drop stands.
        assert outcome.get("code") == "bad_transition", outcome
        assert requests.request_read(root, target["id"])["status"] == "dropped"


def test_t8_two_processes_mint_two_ids(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    with request_row(with_d3=False):
        from .test_cycles_support import run_in_second_process

        first = requests.request_new(root, title="one", body="one")
        code = (
            "record = requests.request_new(root, title='two', body='two')\n"
            "print(record['id'])\n"
        )
        returncode, output = run_in_second_process(root, code)
        assert returncode == 0, output
        assert "CR-002" in output
        assert first["id"] == "CR-001"
        ids = [record["id"] for record in requests.requests_list(root)]
        assert ids == ["CR-001", "CR-002"]


def test_t9_queue_order(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    with request_row(with_d3=False):
        # None: an empty queue.
        assert requests.requests_queued(root) == []
        requests.request_new(root, title="first", body="first")
        # One.
        assert [r["id"] for r in requests.requests_queued(root)] == ["CR-001"]
        # Numbers in numeric order, never string order: CR-002, CR-010,
        # CR-999, CR-1000 -- the last two disagree when sorted as strings.
        for name in ("CR-002", "CR-010", "CR-999", "CR-1000"):
            (root / ".factory" / "requests" / f"{name}.md").write_text(
                "---\n"
                f'id: "{name}"\n'
                'title: "queued"\n'
                'status: "queued"\n'
                'received: "2026-11-26T00:00:00Z"\n'
                'cycle: ""\n'
                "amendment: false\n"
                "---\n\n"
                "body\n",
                encoding="utf-8",
            )
        order = [r["id"] for r in requests.requests_queued(root)]
        assert order == ["CR-001", "CR-002", "CR-010", "CR-999", "CR-1000"]
        # No other status is queued.
        requests.request_set(root, "CR-001", status="dropped")
        assert "CR-001" not in [r["id"] for r in requests.requests_queued(root)]

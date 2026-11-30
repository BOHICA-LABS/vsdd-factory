"""The differential (plan 7, DF): a second judge, written from the procedure
of [[rule:script-origin]] and the states of [[table:script-origin-codes]] read
in the table's order, agrees with ``origin.judge`` on 1,500 generated sessions
(seed 36) — all six keys of the verdict, the reference computed from the
generated world and never from the judge's answer."""

from __future__ import annotations

import hashlib
import os
import random

from vsdd.hooks import launches as LN
from vsdd.hooks import origin as OR

SEED = 36
SESSIONS = 1500
#: The coverage floor (WR-origin-verdict-4): every state of the codes table,
#: ``shipped`` included, is the reference's answer for at least this many of
#: the generated sessions, so no row of CHECKS can be lost — nor a state
#: gained — without the differential measuring in the dark.
COVER = 10
#: The blind floor (WR-origin-verdict-4): at least this many sessions stand
#: on row 15 with the one saved copy unable to be read — the entry speaks of
#: it, and no answer taken from the size alone can be measured there, for the
#: read that faults is the answer.
BLIND_COVER = 10
SESSION = "00000000-0000-4000-8000-000000000001"
AGENT = "afc0f68ae0c912b1a"
TIE = "wf_a2c47ea1-daa"
TWIN = "wf_twin-4be2"
FOREIGN_RUN = "wf_foreign-c03"

DIGEST_A = "ab" * 32
DIGEST_B = "cd" * 32


def _script(body: str) -> str:
    return f"// saved copy\n{body}\n"


# --- the world generator ------------------------------------------------------


def build_session(rng: random.Random, root):
    """One generated session under ``root``: the folders, the ties, the
    record, the payload. Independent dimensions, each drawn fresh — the
    payload shape, a sound one in most draws; the ties 0, 1 or 2; the
    direct-dispatch file; a first entry for the tie that is in most draws a
    non-resume launch whose manifest was read and whose workflow is named,
    later entries resumes of one digest; texture lines of the record's other
    shapes; saved copies 0, 1 or 2, of the entry's size with other bytes, of
    its size and bytes, or of another size altogether; in some draws the one
    saved copy left unable to be read (mode 0o000, the mode put back by the
    test). Returns ``(payload, folder, lines, foreign)``."""
    folder = root / "session"
    project = root / "project"
    (folder / "subagents" / "workflows").mkdir(parents=True)
    (project / ".factory").mkdir(parents=True)

    shape = rng.choice((
        "sound", "sound", "sound", "sound", "sound", "sound",
        "no_agent", "bad_session", "relative", "suffix",
    ))
    payload = {
        "agent_id": AGENT,
        "session_id": SESSION,
        "transcript_path": str(folder) + ".jsonl",
        "cwd": str(project),
    }
    if shape == "no_agent":
        payload["agent_id"] = None
    elif shape == "bad_session":
        payload["session_id"] = "no/slashes"
    elif shape == "relative":
        payload["transcript_path"] = "somewhere/relative.jsonl"
    elif shape == "suffix":
        payload["transcript_path"] = str(folder) + ".txt"

    # The ties: 0, 1 or 2 run directories holding the step's transcript.
    ties = [TIE, TWIN][: rng.choice((0, 1, 1, 1, 2))]
    for run in ties:
        run_dir = folder / "subagents" / "workflows" / run
        run_dir.mkdir()
        (run_dir / f"agent-{AGENT}.jsonl").write_text("", encoding="utf-8")

    # The direct-dispatch file, spelled as the platform spells it.
    if rng.random() < 0.4:
        (folder / "subagents" / f"agent-{AGENT}.jsonl").write_text("", encoding="utf-8")

    # The record: 0 to 3 entries for the tie. The first is in most draws a
    # non-resume launch the manifest read of a named workflow; later entries
    # are resumes of one digest, mostly — the world rows 10 to 15 and
    # `shipped` read, so no state of the codes table is out of reach.
    lines = []
    foreign = rng.random() < 0.04
    for index in range(rng.choice((0, 1, 1, 2, 2, 3))):
        if index == 0:
            lines.append({
                "v": 1, "ts": "t", "session_id": SESSION,
                "run": TIE,
                "digest": rng.choice((DIGEST_A, DIGEST_A, DIGEST_B)),
                "bytes": rng.choice((5, 700, 4096)),
                "manifest": rng.choice(("read", "read", "read", "read", "unreadable")),
                "workflow": rng.choice(("named", "named", "named", "named", "")),
                "keys": ["args"],
                "name": "",
                "resume": rng.random() < 0.2,
            })
        else:
            first = lines[0]
            resumed = rng.random() < 0.85
            lines.append({
                "v": 1, "ts": "t", "session_id": SESSION,
                "run": TIE,
                "digest": first["digest"] if resumed else _other(DIGEST_A, DIGEST_B, first["digest"]),
                "bytes": first["bytes"] if resumed else rng.choice((5, 700, 4096)),
                "manifest": "read",
                "workflow": "named",
                "keys": ["args"],
                "name": "",
                "resume": resumed,
            })

    # Texture: the record's other shapes — a clear, an unread line, an entry
    # of another run's.
    for _ in range(rng.choice((0, 0, 1, 1))):
        kind = rng.choice(("began", "unread", "other"))
        if kind == "began":
            lines.append({"v": 1, "ts": "t", "session_id": SESSION, "began": "clear"})
        elif kind == "unread":
            lines.append({
                "v": 1, "ts": "t", "session_id": SESSION,
                "unread": rng.choice(("run", "script", "both")),
            })
        else:
            lines.append({
                "v": 1, "ts": "t", "session_id": SESSION,
                "run": rng.choice((TWIN, FOREIGN_RUN)),
                "digest": DIGEST_B,
                "bytes": 5,
                "manifest": "read",
                "workflow": "",
                "keys": ["args"],
                "name": "",
                "resume": False,
            })

    # The saved copies: 0, 1 or 2 — of the entry's size and bytes, of its
    # size with other bytes, or of another size altogether.
    copies = []
    for _ in range(rng.choice((0, 1, 1, 1, 2))):
        variant = rng.choice(("match", "other-bytes", "other-size"))
        if variant == "match":
            body = "console.log('shipped');\n" * 3
        elif variant == "other-bytes":
            body = "console.log('changed');\n" * 3  # as long, other bytes
        else:
            body = "// tiny\n"
        copies.append(_script(body))
    scripts = folder / "workflows" / "scripts"
    scripts.mkdir(parents=True)
    for index, text in enumerate(copies):
        (scripts / f"copy{index}-{TIE}.js").write_text(text, encoding="utf-8")

    # The coherent launch: with one copy on disk, the entry speaks of it —
    # its digest and bytes — in most draws, so `shipped` is reachable and the
    # size that differs is the `sources_differ` world.
    if len(copies) == 1 and lines and rng.random() < 0.6:
        entry = next((line for line in lines if line.get("run") == TIE), None)
        if entry is not None:
            entry["digest"] = hashlib.sha256(copies[0].encode("utf-8")).hexdigest()
            entry["bytes"] = len(copies[0].encode("utf-8"))

    # WR-origin-verdict-4: in some draws the single saved copy cannot be read
    # (mode 0o000; the test puts the mode back after both judges have run).
    # Only under one tie, without the foreign line, so the draw lands where
    # row 15 reads the copy; the entry may speak of the copy or not, both
    # worlds reach the read.
    if len(copies) == 1 and ties == [TIE] and not foreign and rng.random() < 0.35:
        os.chmod(scripts / f"copy0-{TIE}.js", 0o000)

    for line in lines:
        LN.append(project, SESSION, line)
    if foreign:
        record = LN.path(project, SESSION)
        record.parent.mkdir(parents=True, exist_ok=True)
        with open(record, "a", encoding="utf-8") as handle:
            handle.write("not json at all\n")
    return payload, folder, lines, foreign


def _other(first: str, second: str, drawn: str) -> str:
    """The one of the two digests that the drawn one is not."""
    return second if drawn == first else first


# --- the reference ------------------------------------------------------------


class _Unreadable(Exception):
    """The record is one no reader can trust: a foreign line is on it."""


def reference(payload, folder, lines, foreign):
    """[[table:script-origin-codes]]'s ``[state.*]`` rows, walked in the
    table's order — the first row that applies is the state, ``shipped`` when
    none does. Every row is computed from the generated world; a row that
    reads the record meets the foreign line, and the walk ends ``unreadable``.
    The verdict's six keys all come from here."""
    agent_id = payload.get("agent_id")
    session_id = payload.get("session_id")
    transcript = payload.get("transcript_path")

    def listing(directory):
        try:
            return os.listdir(directory)
        except OSError:
            return []

    shape_bad = (
        not isinstance(session_id, str) or not session_id
        or not isinstance(transcript, str) or not transcript
    )
    if not shape_bad:
        from vsdd.state.store import safe_segment

        try:
            safe_segment(session_id)
        except Exception:
            shape_bad = True
    if not shape_bad:
        shape_bad = not os.path.isabs(transcript) or not transcript.endswith(".jsonl")

    here = transcript[: -len(".jsonl")] if isinstance(transcript, str) else ""
    ties = []
    if isinstance(transcript, str) and transcript.endswith(".jsonl"):
        for name in listing(here + "/subagents/workflows"):
            if f"agent-{agent_id}.jsonl" in listing(here + "/subagents/workflows/" + name):
                ties.append(name)

    def the_record():
        # The record's trust is whole: a foreign line anywhere on it makes
        # every read of it unreadable, wherever the walk stands.
        if foreign:
            raise _Unreadable()
        began = any("began" in line for line in lines)
        unread = any("unread" in line for line in lines)
        entries = [line for line in lines if line.get("run") == ties[0]] if len(ties) == 1 else []
        return began, unread, entries

    def answer(state, run="", first=None):
        first = first if isinstance(first, dict) else {}
        keys = first.get("keys")
        return {
            "state": state,
            "run": run if isinstance(run, str) else "",
            "workflow": first.get("workflow") if isinstance(first.get("workflow"), str) else "",
            "digest": first.get("digest") if isinstance(first.get("digest"), str) else "",
            "keys": [key for key in keys if isinstance(key, str)] if isinstance(keys, list) else [],
            "name": first.get("name") if isinstance(first.get("name"), str) else "",
        }

    # The rows, in the table's order. Each applies() answers the six keys or
    # None; ``the step's run`` is spoken of only when one tie names it.
    def row_main():
        return answer("main_session") if not agent_id else None

    def row_platform():
        if shape_bad:
            return answer("platform_unrecognised")
        if not ties:
            # ``in neither place``: no run directory, and no direct dispatch
            # in ``subagents/`` either — that other place spares the row.
            if f"agent-{agent_id}.jsonl" in listing(here + "/subagents"):
                return None
            began, _unread, _entries = the_record()
            if not began:
                return answer("platform_unrecognised")
            return None  # the began line: this row does not apply
        if len(ties) == 1:
            _began, unread, entries = the_record()
            if not entries and unread:
                return answer("platform_unrecognised", run=ties[0])
        return None

    def row_direct():
        if not ties and f"agent-{agent_id}.jsonl" in listing(here + "/subagents"):
            return answer("direct_dispatch")
        return None

    def row_cleared():
        if not ties:
            began, _unread, _entries = the_record()
            return answer("session_cleared") if began else None
        if len(ties) == 1:
            began, unread, entries = the_record()
            if began and not entries and not unread:
                return answer("session_cleared", run=ties[0])
        return None

    def row_several():
        return answer("several_ties") if len(ties) > 1 else None

    def row_no_record():
        if len(ties) == 1:
            _began, _unread, entries = the_record()
            if not entries:
                return answer("no_launch_record", run=ties[0])
        return None

    def with_first(state):
        _began, _unread, entries = the_record()
        return answer(state, run=ties[0], first=entries[0]) if entries else None

    def row_sources_differ():
        if len(ties) != 1:
            return None
        _began, _unread, entries = the_record()
        if not entries:
            return None
        mine = [name for name in listing(here + "/workflows/scripts")
                if name.endswith(f"-{ties[0]}.js")]
        if len(mine) != 1:
            return None  # row no_saved_copy's answer, again only by a swap
        try:
            with open(here + "/workflows/scripts/" + mine[0], "rb") as handle:
                data = handle.read()
        except OSError as exc:
            raise _Unreadable() from exc
        first = entries[0]
        if len(data) != first.get("bytes") or hashlib.sha256(data).hexdigest() != first.get("digest"):
            return answer("sources_differ", run=ties[0], first=first)
        return None

    rows = (
        ("main_session", row_main),
        ("platform_unrecognised", row_platform),
        ("direct_dispatch", row_direct),
        ("session_cleared", row_cleared),
        ("several_ties", row_several),
        ("no_launch_record", row_no_record),
        ("resumed_elsewhere", lambda: with_first("resumed_elsewhere")
            if _first_resume() else None),
        ("launch_conflict", lambda: with_first("launch_conflict")
            if _later_conflict() else None),
        ("no_reference", lambda: with_first("no_reference")
            if _first_cell("manifest") == "unreadable" else None),
        ("not_shipped", lambda: with_first("not_shipped")
            if _first_cell("workflow") == "" else None),
        ("no_saved_copy", lambda: with_first("no_saved_copy")
            if _copies() != 1 else None),
        ("sources_differ", row_sources_differ),
    )

    def _first_resume():
        _began, _unread, entries = the_record()
        return bool(entries) and entries[0].get("resume") is True

    def _later_conflict():
        _began, _unread, entries = the_record()
        if not entries:
            return False
        digests = {line.get("digest") for line in entries if isinstance(line.get("digest"), str)}
        return any(line.get("resume") is not True for line in entries[1:]) or len(digests) > 1

    def _first_cell(field):
        _began, _unread, entries = the_record()
        if not entries:
            return None
        value = entries[0].get(field)
        return value if isinstance(value, str) else None

    def _copies():
        return len([
            name for name in listing(here + "/workflows/scripts")
            if name.endswith(f"-{ties[0]}.js")
        ])

    try:
        for _state, applies in rows:
            found = applies()
            if found is not None:
                return found
        if len(ties) == 1:
            _began, _unread, entries = the_record()
            if entries:
                return answer("shipped", run=ties[0], first=entries[0])
        return answer("unreadable")
    except _Unreadable:
        return answer("unreadable")


def test_differential(tmp_path):
    """1,500 generated sessions (seed 36), both judges agree on every key of
    the verdict; a disagreement prints the keys that differ. Over the same
    sessions the reference's answers cover every state of the codes table,
    ``shipped`` included, at least :data:`COVER` times each, and at least
    :data:`BLIND_COVER` sessions stand on the copy row with the one saved copy
    unable to be read (WR-origin-verdict-4) — the generated world reaches the
    states, so a row of CHECKS removed, or a comparison taken from the size
    alone, is a differential that fails and not a checker passing where it
    cannot measure. As root a mode-0o000 copy reads as any other, so the
    agreement is measured there too, and only the blind floor — which a copy
    no read can fault cannot reach — waits for a reader the mode faults."""
    rng = random.Random(SEED)
    counted: dict[str, int] = {}
    blind = 0
    for index in range(SESSIONS):
        payload, folder, lines, foreign = build_session(rng, tmp_path / f"g{index:04d}")
        got = OR.judge(dict(payload), str(tmp_path / f"g{index:04d}" / "project"), wait=0.0)
        want = reference(payload, folder, lines, foreign)
        counted[want["state"]] = counted.get(want["state"], 0) + 1
        assert got == want, (
            index,
            {key: (got[key], want[key]) for key in want if got[key] != want[key]},
            payload,
        )
        # The blind copies (WR-origin-verdict-4): a session whose one saved
        # copy is at mode 0o000. With the entry otherwise coherent the
        # reference answers ``unreadable`` — every row before the copy's
        # answers with another name — so the copy's read faulted on row 15's
        # path, read by both judges. The modes go back either way.
        scripts_dir = folder / "workflows" / "scripts"
        if scripts_dir.is_dir():
            sealed = [
                copy for copy in scripts_dir.iterdir() if (copy.stat().st_mode & 0o777) == 0
            ]
            if sealed and want["state"] == "unreadable":
                blind += 1
            for copy in sealed:
                os.chmod(copy, 0o644)
    for state in (*OR.STATES, OR.SHIPPED):
        assert counted.get(state, 0) >= COVER, (state, counted)
    if hasattr(os, "geteuid") and os.geteuid() != 0:  # root reads a sealed copy
        assert blind >= BLIND_COVER, blind

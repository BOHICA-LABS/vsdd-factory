"""The deferred item (3.4; D5, RR L1): written, retired, the examples of
the plan's 5.1 and 5.3, and the row's gate on the lock entry."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from . import flags_lifecycle_project as FL
from .flags_project import KEY, write_record
from .state_fixtures import CYCLE, spec_file


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _on_config(root):
    """factory.toml with flags on: the person's ``enabled`` and the granted
    ``[flags.approved]`` (5.4: ``[flags]`` at a grant)."""
    path = root / ".factory" / "factory.toml"
    text = path.read_text(encoding="utf-8")
    text += (
        "\n[flags]\nenabled = true\n"
        "[flags.approved]\ndecision = \"ADR-007\"\nsource = \"named\"\n"
    )
    path.write_text(text, encoding="utf-8")
    return _config(root)


def _record_rel(key: str) -> str:
    from vsdd.state.artifacts import percent_stem

    return f"stories/flags/{percent_stem(key)}.md"


def _ctx(root, run: str = ""):
    return SimpleNamespace(root=root, run_id=run, cycle=CYCLE, errors=[],
                           opened=[])


def _lock(root, run: str) -> None:
    from tests.unit import flags_lifecycle_project as FL

    FL.lock(root, run)


def test_written(tmp_path):
    """it::written — a committed record, inherited and temporary: the item
    is written, ``decided`` the day the record was committed (RR L1);
    again: no second write; off: nothing (row 3, 4)."""
    from vsdd.flags.lifecycle import items, keep_items, unit_of
    from vsdd.state.artifacts import percent_stem

    root = FL.project(tmp_path)
    rel = _record_rel(KEY)
    write_record(root, KEY, origin="inherited")
    spec_file(root, rel, (root / ".factory" / rel).read_text(encoding="utf-8"))
    config = _on_config(root)

    answer = items(root, config)
    assert answer["problems"] == []
    item = root / ".factory" / f"deferred/flag-{percent_stem(KEY)}.md"
    assert answer["written"] == [f"deferred/flag-{percent_stem(KEY)}.md"]
    text = item.read_text(encoding="utf-8")
    assert 'title: "Remove flag checkout-v2"' in text
    assert f'source: "flag:{KEY}"' in text
    assert 'target: "unscheduled"' in text
    assert "decided: " in text
    day = _committed_day(root, ".factory/" + rel)
    assert f"decided: {day}" in text
    assert unit_of(KEY) is not None
    assert "No decision can ask about this flag" not in text

    # again: no write; the rule is stateless (5.2)
    answer = items(root, config)
    assert answer["written"] == [] and answer["retired"] == []

    # off: nothing at all
    off = FL.project(tmp_path / "off")
    answer = items(off, _config(off))
    assert answer == {"written": [], "retired": [], "problems": []}

    # the row: no lock entry names the run, nothing; with one, it answers
    ctx = _ctx(root)
    keep_items(ctx)
    assert ctx.errors == []
    _lock(root, "r-1")
    ctx = _ctx(root, run="r-1")
    keep_items(ctx)
    assert ctx.errors == []

    # the gate, both ways, on a fresh project whose item is unwritten: a
    # run no lock entry names writes nothing, a named one writes the item
    late = FL.project(tmp_path / "late")
    late_rel = _record_rel(KEY)
    write_record(late, KEY, origin="inherited")
    spec_file(late, late_rel,
              (late / ".factory" / late_rel).read_text(encoding="utf-8"))
    _on_config(late)
    keep_items(_ctx(late, run="r-other"))
    assert not (late / ".factory" / "deferred"
                / f"flag-{percent_stem(KEY)}.md").exists()
    _lock(late, "r-other")
    ctx = _ctx(late, run="r-other")
    keep_items(ctx)
    assert ctx.errors == []
    assert (late / ".factory" / "deferred"
            / f"flag-{percent_stem(KEY)}.md").exists()


def _plant_record(root, key: str, *, title: str, swap: tuple) -> None:
    """One record committed to the state tree with one field swapped."""
    write_record(root, key, origin="inherited", title=title)
    rel = _record_rel(key)
    path = root / ".factory" / rel
    path.write_text(path.read_text(encoding="utf-8").replace(*swap),
                    encoding="utf-8")
    spec_file(root, rel, path.read_text(encoding="utf-8"))


def _committed_day(root, rel: str) -> str:
    from vsdd.state.store import git

    inner = rel[len(".factory/"):] if rel.startswith(".factory/") else rel
    return git(root / ".factory", "log", "--diff-filter=A", "--format=%cs",
               "--", inner).strip().splitlines()[0]


def test_retired(tmp_path):
    """it::retired — permanent, dropped and removed records have their item
    retired, the item proved ours by its ``source`` (5.3); a planned flag
    writes nothing (3.4's examples)."""
    from vsdd.flags.lifecycle import items
    from vsdd.state.artifacts import percent_stem

    root = FL.project(tmp_path)
    config = _on_config(root)
    # a permanent flag whose item is there
    _plant_record(root, "steady", title="Steady",
                  swap=("lifetime: temporary", "lifetime: permanent"))
    steady_item = root / ".factory" / f"deferred/flag-{percent_stem('steady')}.md"
    steady_item.parent.mkdir(parents=True, exist_ok=True)
    steady_item.write_text(
        "---\ntitle: Remove flag steady\nsource: flag:steady\n"
        "target: unscheduled\ndecided: 2026-12-01\n---\n\n", encoding="utf-8")
    # a dropped flag
    _plant_record(root, "gone", title="Gone",
                  swap=("status: active", "status: dropped"))
    gone_item = root / ".factory" / f"deferred/flag-{percent_stem('gone')}.md"
    gone_item.write_text(
        "---\ntitle: Remove flag gone\nsource: flag:gone\n"
        "target: unscheduled\ndecided: 2026-12-01\n---\n\n", encoding="utf-8")

    answer = items(root, config)
    assert answer["problems"] == []
    assert set(answer["retired"]) == {
        f"deferred/flag-{percent_stem('steady')}.md",
        f"deferred/flag-{percent_stem('gone')}.md",
    }
    assert not steady_item.exists() and not gone_item.exists()

    # planned: nothing written for it
    write_record(root, "early", story="S-9.99", origin="new")
    answer = items(root, config)
    assert answer["written"] == []

    # a removed flag: a delivered story naming the key with flag_change
    # remove, its item retired (3.4; the break retires by name alone)
    from pathlib import Path

    from .flags_project import TEXT_STORY, deliver as _deliver_story

    write_record(root, "bye", origin="inherited", title="Bye")
    bye_rel = _record_rel("bye")
    spec_file(root, bye_rel,
              (root / ".factory" / bye_rel).read_text(encoding="utf-8"))
    bye_item = root / ".factory" / f"deferred/flag-{percent_stem('bye')}.md"
    bye_item.parent.mkdir(parents=True, exist_ok=True)
    bye_item.write_text(
        "---\ntitle: Remove flag bye\nsource: flag:bye\n"
        "target: unscheduled\ndecided: 2026-12-01\n---\n\n", encoding="utf-8")
    story = Path(root) / ".factory/stories/E-9/S-9.12.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text(
        TEXT_STORY.format(sid="S-9.12", flag='"bye"',
                          flag_change="remove").replace("cycle: c1",
                                                        "cycle: c-1"),
        encoding="utf-8")
    _deliver_story(root, "S-9.12")
    answer = items(root, config)
    assert answer["problems"] == []
    assert f"deferred/flag-{percent_stem('bye')}.md" in answer["retired"]
    assert not bye_item.exists()


def test_not_ours(tmp_path):
    """it::not_ours — 5.3: a person's ``flag-day.md`` stays."""
    from vsdd.flags.lifecycle import items

    root = FL.project(tmp_path)
    config = _on_config(root)
    person = root / ".factory" / "deferred/flag-day.md"
    person.parent.mkdir(parents=True, exist_ok=True)
    person.write_text("---\ntitle: Flag day\nsource: person\ntarget: unscheduled\n"
                      "decided: 2026-12-01\n---\n\nParty.\n", encoding="utf-8")
    # a removable record whose planted item carries another flag's source:
    # 5.3's proof keeps it (the break retires by name alone)
    write_record(root, "steady", origin="inherited",
                 title="Steady")
    steady_rel = _record_rel("steady")
    spec_file(root, steady_rel,
              (root / ".factory" / steady_rel).read_text(encoding="utf-8"))
    steady_text = (root / ".factory" / steady_rel).read_text(encoding="utf-8")
    spec_file(root, steady_rel,
              steady_text.replace("lifetime: temporary", "lifetime: permanent"))
    steady_item = root / ".factory" / "deferred/flag-steady.md"
    steady_item.write_text("---\ntitle: Remove flag steady\n"
                           "source: flag:checkout-v2\ntarget: unscheduled\n"
                           "decided: 2026-12-01\n---\n\n", encoding="utf-8")
    answer = items(root, config)
    assert person.exists()
    assert steady_item.exists()  # not ours: another flag's source
    assert answer["retired"] == []


@pytest.mark.parametrize("key, unaskable", [
    ("Legacy Flag é", True),
    ("a/b", True),
    ("a..b", True),
    ("k" * 150, False),
    pytest.param("k" * 240, False, id="long240", marks=pytest.mark.xfail(
        reason="WR-flags-lifecycle-F1-1: the register's checked write stages "
               "through a name built from the target's name, past the "
               "filename limit at this stem; state/store.py is not this "
               "unit's file", strict=False)),
    ("tab\there", True),
], ids=["legacy", "slash", "dots", "long150", "long240", "tab"])
def test_odd(tmp_path, key, unaskable):
    """it::odd, ::unaskable — 5.1's row three, the six keys: each item
    written, then retired once its record asks it, the ``source`` the one
    text of D5 both ways; a key with no decision id carries D4's line."""
    from vsdd.flags.lifecycle import items, unit_of
    from vsdd.state.artifacts import percent_stem

    root = FL.project(tmp_path)
    config = _on_config(root)
    write_record(root, key, origin="inherited", title="Odd")
    rel = _record_rel(key)
    spec_file(root, rel,
              (root / ".factory" / rel).read_text(encoding="utf-8"))
    answer = items(root, config)
    assert answer["problems"] == []
    stem = f"deferred/flag-{percent_stem(key)}.md"
    assert answer["written"] == [stem]
    item = root / ".factory" / stem
    text = item.read_text(encoding="utf-8")
    cleaned = "".join(ch for ch in key if ch.isprintable())[:100]
    assert f'source: "flag:{cleaned}"' in text, (key, text)
    assert f"title: \"{('Remove flag ' + key)[:100]}\"" in text
    if unaskable:
        assert unit_of(key) is None
        assert "No decision can ask about this flag" in text
    else:
        assert unit_of(key) is not None

    # the record asks its item retired: the proof matches what was
    # written, the odd keys included
    path = root / ".factory" / rel
    spec_file(root, rel, path.read_text(encoding="utf-8").replace(
        "lifetime: temporary", "lifetime: permanent"))
    answer = items(root, config)
    assert answer["problems"] == []
    assert answer["retired"] == [stem]
    assert not item.exists()


def test_busy_register(tmp_path, monkeypatch):
    """it::faults — the register busy: the line of ``problems``, no raise
    (5.1; ``items`` raises nothing)."""
    from vsdd.flags.lifecycle import items
    from vsdd.state.store import StoreBusy

    root = FL.project(tmp_path)
    config = _on_config(root)

    def busy(*a, **kw):
        raise StoreBusy("busy", "flush.lock is held by another process")

    monkeypatch.setattr("vsdd.state.store.locked", busy)
    answer = items(root, config)
    assert answer["written"] == [] and answer["retired"] == []
    assert answer["problems"], "the busy register is named"
    assert "busy" in answer["problems"][0]


def test_faults(tmp_path):
    """it::faults — 5.1: a record that cannot be read is a line of
    ``problems``, never a raise; a lock file that cannot be read is a line
    of ``ctx.errors`` (WR-flags-lifecycle-8)."""
    from vsdd.flags.lifecycle import items, keep_items

    root = FL.project(tmp_path)
    config = _on_config(root)
    broken = root / ".factory" / "stories/flags/broken.md"
    broken.parent.mkdir(parents=True, exist_ok=True)
    broken.write_text("---\nnope\n", encoding="utf-8")
    answer = items(root, config)
    assert answer["problems"], "the corrupt record is named"
    assert "cannot be read" in answer["problems"][0]

    # an unreadable lock.json: the row's gate names the fault
    local = root / ".factory" / "local"
    local.mkdir(parents=True, exist_ok=True)
    (local / "lock.json").write_text("{broken", encoding="utf-8")
    ctx = _ctx(root, run="r-1")
    keep_items(ctx)
    assert ctx.errors and "lock" in ctx.errors[0], ctx.errors


def test_config_broken_after_the_load(tmp_path):
    """it — WR-flags-lifecycle-C2-2: ``items`` reads the configuration
    once, the caller's ``config`` serving the removal key and the writes:
    a factory.toml broken after the load is answered by the row, never a
    ``ConfigError`` out of it (plan 3.4: raises nothing)."""
    from vsdd.state.artifacts import percent_stem
    from vsdd.flags.lifecycle import items

    root = FL.project(tmp_path)
    rel = _record_rel(KEY)
    write_record(root, KEY, origin="inherited")
    spec_file(root, rel, (root / ".factory" / rel).read_text(encoding="utf-8"))
    config = _on_config(root)
    # the file breaks after the config is loaded: no second read anywhere
    path = root / ".factory" / "factory.toml"
    keep = path.read_text(encoding="utf-8")
    path.write_text("[flags\nbroken", encoding="utf-8")
    try:
        answer = items(root, config)
    finally:
        path.write_text(keep, encoding="utf-8")
    assert answer["problems"] == [], answer["problems"]
    assert answer["written"] == [f"deferred/flag-{percent_stem(KEY)}.md"]


def test_two_clones(tmp_path):
    """it::two_clones — RR L1: the item's ``decided`` is the day the
    record's commit carries, the same on both clones even when the clones'
    clocks run on different days (break: decided today). The record is
    committed on a fixed day, so the suite is red on no calendar
    (WR-flags-lifecycle-C1-1)."""
    import unittest.mock
    from pathlib import Path

    from vsdd.flags.lifecycle import items
    from vsdd.state.artifacts import percent_stem
    from ._team_sync import F, pair

    ns = pair(tmp_path)
    a, b = ns.origin, ns.clone
    _join(ns)
    _on_config(a)
    rel = _record_rel(KEY)
    write_record(a, KEY, origin="inherited")
    _git_state(a, "add", "-A", "--", rel,
               when="2026-11-01T12:00:00Z")
    _git_state(a, "commit", "-m", "flag record", "--", rel,
               when="2026-11-01T12:00:00Z")
    _git_state(a, "push", "shared", F)
    _git_state(b, "fetch", "upstream")
    _git_state(b, "reset", "--hard", f"upstream/{F}")
    _on_config(b)  # the reset restored the committed factory.toml
    day_a = _committed_day(a, ".factory/" + rel)
    assert day_a == "2026-11-01"

    # the clones run on two different days; the day the item carries is
    # the record commit's, not either clone's today
    with unittest.mock.patch("vsdd.state.store.now",
                             return_value="2026-12-04T00:00:00Z"):
        answer_a = items(a, _config(a))
    with unittest.mock.patch("vsdd.state.store.now",
                             return_value="2026-12-05T00:00:00Z"):
        answer_b = items(b, _config(b))
    item_rel = Path(f".factory/deferred/flag-{percent_stem(KEY)}.md")
    text_a = (a / item_rel).read_text(encoding="utf-8")
    text_b = (b / item_rel).read_text(encoding="utf-8")
    assert answer_a["written"] == answer_b["written"] == [item_rel.as_posix()[len(".factory/"):]]
    assert text_a == text_b
    assert f"decided: {day_a}" in text_a
    assert answer_a["problems"] == [] and answer_b["problems"] == []


def _join(ns) -> None:
    """Clone B joins by the real ``vsdd init`` and its first sync."""
    import io

    from vsdd.cli import dispatch
    from vsdd.state.sync import sync

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    after = sync(ns.clone, "sync")
    assert after["state"] == "synced", after["error"]


def _git_state(root, *args, when: str | None = None) -> None:
    import os
    import subprocess

    env = dict(os.environ)
    if when is not None:
        env["GIT_AUTHOR_DATE"] = when
        env["GIT_COMMITTER_DATE"] = when
    subprocess.run(["git", *args], cwd=root / ".factory", check=True,
                   capture_output=True, env=env)


def test_killed(tmp_path):
    """it::killed — 5.2: a kill between the record's write and its commit
    leaves no item (no commit holds the record, the rule is stateless);
    the next checkpoint, the flush having committed the record, writes it
    (WR-flags-lifecycle-12)."""
    from vsdd.flags.lifecycle import items
    from vsdd.state.artifacts import percent_stem

    root = FL.project(tmp_path)
    rel = _record_rel(KEY)
    write_record(root, KEY, origin="inherited")  # written, not yet committed
    config = _on_config(root)
    answer = items(root, config)
    assert answer["written"] == [] and answer["problems"] == []

    # the flush commits the record: the next checkpoint finishes the item
    spec_file(root, rel, (root / ".factory" / rel).read_text(encoding="utf-8"))
    answer = items(root, config)
    assert answer["problems"] == []
    assert answer["written"] == [f"deferred/flag-{percent_stem(KEY)}.md"]


def test_examples(tmp_path):
    """it::examples — 3.4's examples by hand: a committed inherited record
    whose lifetime is no temporary writes no item, and no problem
    (WR-flags-lifecycle-12)."""
    from vsdd.flags.lifecycle import items

    root = FL.project(tmp_path)
    config = _on_config(root)
    write_record(root, "foggy", origin="inherited", title="Foggy")
    rel = _record_rel("foggy")
    text = (root / ".factory" / rel).read_text(encoding="utf-8")
    spec_file(root, rel, text.replace("lifetime: temporary\n", ""))
    answer = items(root, config)
    assert answer["written"] == []
    assert answer["retired"] == []
    assert answer["problems"] == []


def test_record_day(tmp_path):
    """it — RR L1: ``decided`` is the FIRST addition's day: a record
    added, removed and added again in the mount's git reads the first
    addition, not the last commit's day (WR-flags-lifecycle-20)."""
    import os
    import subprocess

    from vsdd.flags.lifecycle import _record_day

    root = FL.project(tmp_path)
    rel = _record_rel(KEY)
    write_record(root, KEY, origin="inherited")

    def _git(*args, day):
        env = dict(os.environ,
                   GIT_AUTHOR_DATE=f"{day}T12:00:00Z",
                   GIT_COMMITTER_DATE=f"{day}T12:00:00Z")
        subprocess.run(["git", *args], cwd=root / ".factory", check=True,
                       capture_output=True, env=env)

    path = root / ".factory" / rel
    _git("add", "-A", "--", rel, day="2026-11-01")
    _git("commit", "-m", "the record", "--", rel, day="2026-11-01")
    path.unlink()
    _git("add", "-A", "--", rel, day="2026-11-02")
    _git("commit", "-m", "gone", "--", rel, day="2026-11-02")
    write_record(root, KEY, origin="inherited")
    _git("add", "-A", "--", rel, day="2026-11-03")
    _git("commit", "-m", "again", "--", rel, day="2026-11-03")

    assert _record_day(root, f".factory/{rel}") == "2026-11-01"


def test_unaskable_under_auto(tmp_path):
    """it::unaskable — under ``removal = "auto"`` the unaskable flag's item
    carries no D4 line: the story is written at once, so the line's ways
    out are not this flag's (WR-flags-lifecycle-10)."""
    from vsdd.flags.lifecycle import items, unit_of
    from vsdd.state.artifacts import percent_stem

    root = FL.project(tmp_path)
    _on_config(root)
    path = root / ".factory" / "factory.toml"
    path.write_text(path.read_text(encoding="utf-8") + 'removal = "auto"\n',
                    encoding="utf-8")
    config = _config(root)
    write_record(root, "a..b", origin="inherited", title="Dotty")
    rel = _record_rel("a..b")
    spec_file(root, rel, (root / ".factory" / rel).read_text(encoding="utf-8"))
    answer = items(root, config)
    assert answer["problems"] == []
    stem = f"deferred/flag-{percent_stem('a..b')}.md"
    assert answer["written"] == [stem]
    text = (root / ".factory" / stem).read_text(encoding="utf-8")
    assert unit_of("a..b") is None
    assert "No decision can ask about this flag" not in text

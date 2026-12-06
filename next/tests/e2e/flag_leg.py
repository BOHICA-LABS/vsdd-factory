"""The ``behind-flag`` leg's check: F-STORY over the stored records (plan
flags-duties.md 3.5; the check ``flag_story`` of the group ``enforceable``).

One check, :func:`check_flag_story`, read from ``vsdd.state.steps``: the
newest passing green entry's ``metrics.flags`` must name the story's key,
serve on, off and default each at least once, hold an on-suite that ran,
and a stored review record must account for ``flag-off:<key>`` as
``checked``. A record or a key absent is a failed, counted answer that says
which: never a silent pass (5.1; the oracle ``NotMeasurable`` of the
story probe is this check's nearest model).

The leg's checks keep the origin driver last (``legs.probe_for``): the
story probe's general checks, then this one, then
``tests.e2e.origin_driver.check_origin_driver``.
"""

from __future__ import annotations

#: The key the leg's story ships behind: the one home is the overlay's
#: story record (``factory/stories/E-1/S-1.01.md``, ``flag: median``), and
#: the checks read it from the records, never from a second frontmatter
#: reader. The leg serves this one overlay, so the key stands here.
KEY = "median"

_ITEM = "flag-off:{key}"
_GROUP = "enforceable"
_CHECK = "flag_story"


def check_flag_story(evidence) -> object:
    """The ``behind-flag`` leg's own check (3.5): the flags evidence of
    the newest passing green, and the review's account of the flag-off
    state. Every miss says what could not be measured."""
    from tests.e2e.probe import Result
    from vsdd.state.steps import steps_list

    records = steps_list(evidence.project)
    green, entry, ts = _newest_passing_green(evidence.project, records)
    if green is None:
        return Result(_CHECK, _GROUP, False,
                      "not measurable: no passing green in the stored step records")
    # The evidence lives in the passing green ENTRY: the step-result
    # schema's gate-result objects carry `metrics`, and gatelib's F-STAMP
    # writes `metrics["flags"]` there (WR-flags-duties-2) -- the step
    # record has no metrics of its own.
    metrics = entry.get("metrics") if isinstance(entry.get("metrics"), dict) else {}
    flags = metrics.get("flags")
    if not isinstance(flags, dict):
        return Result(_CHECK, _GROUP, False,
                      "not measurable: the last passing green carries no flags evidence")
    key = str(flags.get("key", ""))
    if key != KEY:
        return Result(_CHECK, _GROUP, False,
                      f"not measurable: the flags evidence names key {key!r}, "
                      f"not {KEY!r}")
    states = _counts(flags.get("states"))
    if states is None:
        shape = "absent" if flags.get("states") is None else type(
            flags.get("states")).__name__
        return Result(_CHECK, _GROUP, False,
                      f"not measurable: states is {shape}, not a mapping of "
                      "on, off and default")
    for name, count in states.items():
        if count <= 0:
            return Result(_CHECK, _GROUP, False,
                          f"not measurable: states.{name} is {count}, not a served state")
    if not _on_suite_ran(flags.get("on_suite")):
        return Result(_CHECK, _GROUP, False,
                      "not measurable: the on-suite did not run (on_suite.ran)")
    if not _review_checked(records, key):
        return Result(_CHECK, _GROUP, False,
                      f"not measurable: no review record marks "
                      f"{_ITEM.format(key=key)} checked")
    return Result(_CHECK, _GROUP, True,
                  f"the flag {key} is measured (green at {ts[:12]}): on, off and "
                  f"default served, the on-suite ran, the review accounts for "
                  f"{_ITEM.format(key=key)}")


# --------------------------------------------------------------------------
# The records


def _newest_passing_green(project, records) -> tuple[dict | None, dict | None, str]:
    """The newest passing green entry of the step records, with its record
    and stamp. One home for the order (WR-flags-duties-8): the story
    probe's ``_stored_gates``, whose key is the entry's own
    ``step.recorded`` line -- never the store's path order, which is
    alphabetical by step name, not time -- ties broken by the step's
    name."""
    from tests.e2e.probes.story import _stored_gates

    for gate in reversed(_stored_gates(project, "green")):
        for record in records:
            if (record.get("step") or {}) != gate["step"]:
                continue
            for entry in record.get("gates") or []:
                if entry.get("gate") == "green" \
                        and entry.get("passed") is True \
                        and entry.get("sha") == gate["sha"]:
                    return record, entry, gate["ts"]
    return None, None, ""


def _counts(raw) -> dict | None:
    """The three state counts, from a mapping only (5.1): each of on, off
    and default present and an ``int`` above 0 that is not a bool, or a
    non-empty list read by its length. A ``states`` that is itself a
    list, a number, a bool or absent is unmeasurable -- a whole list read
    as its length would serve a state nobody measured
    (WR-flags-duties-4)."""
    if not isinstance(raw, dict):
        return None
    counts: dict[str, int] = {}
    for name in ("on", "off", "default"):
        if name not in raw:
            return None
        value = raw[name]
        if isinstance(value, list):
            counts[name] = len(value)
        elif isinstance(value, int) and not isinstance(value, bool):
            counts[name] = value
        else:
            return None
    return counts


def _on_suite_ran(on_suite) -> bool:
    """``on_suite.ran`` true: the on-run of the flag's suite stood."""
    return isinstance(on_suite, dict) and bool(on_suite.get("ran"))


def _review_checked(records, key: str) -> bool:
    """Whether a stored review record's coverage marks
    ``flag-off:<key>`` ``checked`` (the review-data schema's own shape)."""
    wanted = _ITEM.format(key=key)
    for record in records:
        if not str((record.get("step") or {}).get("name", "")).startswith("review"):
            continue
        data = record.get("data") or {}
        coverage = data.get("coverage") or []
        for entry in coverage:
            if isinstance(entry, dict) and str(entry.get("item", "")) == wanted \
                    and entry.get("state") == "checked":
                return True
    return False

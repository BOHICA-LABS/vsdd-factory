"""F-FILL (package F1; tables/flag-checks.toml, the survey's step): the
survey keeps ``[flags.approved]`` of ``factory.toml`` equal to the approved
proposal, and writes the inherited records while flags are on.

One call, :func:`fill`, never raises: every fault of the input or the store
is the ``refused`` state with its ``error``, and what was done before it
stands in the lists. The toolchain comparison and the writes of
``factory.toml`` and the memory happen under ``flush.lock`` (plan D12); the
scan of the integration head runs outside it. A refused fill is heard four
ways (RESOLUTIONS-state P12): a line of ``config.notes`` (the row adds it),
the memory's ``refused``, the status problem ``flags_fill_refused`` and
F-REQUIRE's ``unmeasured``.

The destructive action of the unit is the rewrite of ``factory.toml``. Its
proof (plan 5.3), on the bytes read under the lock: the new text parses; its
parse is the old one but for ``flags.approved``; the loader takes it; and
every old line outside the region is there, in order. Failing that, nothing
is written.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from . import settings as ST

__all__ = ["MEMORY", "fill", "memory"]

#: The memory of the last scan, under the state directory
#: (topics/state-layout.md; finding FP-1).
MEMORY = "local/flags.json"

_MEMORY_CAP = 4000


def _result(state: str, *, approved=None, recorded=None, disagree=None,
            skipped=None, scanned: bool = False, head: str = "", error: str = "") -> dict:
    """The eight keys of the answer (plan 3.2), built on every path."""
    return {
        "state": state,
        "approved": list(approved or ()),
        "recorded": list(recorded or ()),
        "disagree": list(disagree or ()),
        "skipped": list(skipped or ()),
        "scanned": bool(scanned),
        "head": head,
        "error": str(error or ""),
    }


def memory(root) -> dict:
    """The memory of the last scan, ``{}`` when there is none or it does
    not read (5.1's status row: a corrupt memory is no ``fill``)."""
    from ..state.store import root_of

    path = Path(root_of(root)) / ".factory" / MEMORY
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    try:
        parsed = json.loads(text)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def fill(root, *, now=None) -> dict:
    """The survey's fill: keep ``[flags.approved]`` equal to the approved
    proposal, stamp the inherited records while flags are on, remember the
    scan. Never raises. The busy lock is caught by its type (finding
    WR-flags-plan-22): it is refused, and the memory's ``refused`` is not
    written."""
    from ..state.store import StoreBusy

    try:
        return _fill(Path(root), now=now)
    except StoreBusy as exc:
        return _result("refused", error=f"the store is busy: {exc}")
    except Exception as exc:  # noqa: BLE001 - the step raises nothing
        return _result("refused", error=f"{type(exc).__name__}: {exc}")


def _fill(root: Path, *, now=None) -> dict:
    from ..config import ConfigError
    from ..state.artifacts import ArtifactError
    from ..state.decisions import spec_approved
    from ..state.store import root_of
    from .plan_checks import flags_state, hub_layout, tc_table

    root = Path(root_of(root))
    table, tc_rel, problem = tc_table(root)
    if not isinstance(table, dict):
        if problem and problem != "absent":
            _remember_refused(root, problem, now=now)
            return _result("refused", error=problem)
        return _result("none")
    # 3.2's first row: no approved spec, nothing copied (finding
    # WR-flags-plan-6)
    approved_ok, _who = spec_approved(root)
    if not approved_ok:
        return _result("none")
    config = _load_config(root)

    try:
        cleaned = ST.check(table, "approved", "[flags] of the toolchain file")
    except ConfigError as exc:  # a proposal that is no proposal
        error = f"the proposal is not valid: {exc}"
        _remember_refused(root, error, now=now)
        return _result("refused", error=error)

    approved_new = dict(cleaned)
    enabled = _decide_enabled(root, cleaned)
    if enabled is None:
        approved_new.pop("enabled", None)
    else:
        approved_new["enabled"] = enabled

    # the comparison and the write hold one lock (plan 5.2, finding
    # WR-flags-plan-15)
    changed, error = _write_factory(root, approved_new)
    if error:
        _remember_refused(root, error, now=now)
        return _result("refused", approved=changed, error=error)
    if changed:
        _remember(root, head="", patterns="", approved=changed, now=now)
    state = "current" if not changed else "filled"
    if changed:
        config = _load_config(root)  # the written table's values, for the scan
    # the loader's state decides, never the approved table's key (finding
    # WR-flags-plan-4)
    state_on, _flags_now = flags_state(config)
    state_on = state_on == "on"
    if not state_on:
        return _result(state, approved=changed)
    if hub_layout(config):
        # FP-6: a hub is copied, never scanned (finding WR-flags-plan-3)
        return _result(state, approved=changed, scanned=False)
    # a git fault at the head goes through the memory's ``refused``
    # (finding WR-flags-plan-C2-1): the catch-all below answers refused
    # without remembering, and the status's ``flags_fill_refused`` must
    # name the fault (5.1's fill row, RS P12)
    from ..state.gitrun import GitError

    try:
        head = _head(root)
    except GitError as exc:
        error = f"GitError: {exc}"
        _remember_refused(root, error, now=now)
        return _result("refused", error=error)
    previous = memory(root)
    same = (
        previous.get("head") == head
        and str(previous.get("patterns", "")) == _patterns_digest(cleaned)
    )
    if same and not changed:
        return _result("current", approved=changed, scanned=False, head=head)
    known = _known_keys(root)
    found, scan_problems = _scan_keys(root, config, head, cleaned)
    if scan_problems:
        error = "; ".join(scan_problems)
        _remember_refused(root, error, now=now)
        return _result("refused", approved=changed, recorded=[],
                       skipped=[], head=head, error=error)
    disagree = sorted(
        key for key, fallbacks in found.items() if len(fallbacks) > 1
    )
    recorded: list[str] = []
    skipped: list[dict] = []
    for key in sorted(found):
        if key in known or not key:
            continue
        fallbacks = found[key]
        row = {"title": key, "type": "unknown", "origin": "inherited",
               "lifetime": "unknown"}
        if len(fallbacks) == 1 and "" not in fallbacks:
            row["default"] = _scalar_text(next(iter(fallbacks)))
        try:
            from ..state.catalogue import stamp

            stamp(root, "flag", key, row, config=config, tidy=False)
            recorded.append(key)
        except ArtifactError as exc:
            skipped.append({"key": key, "reason": str(exc)})
        except (OSError, ValueError) as exc:  # 5.1's fill row
            error = f"the record {key!r} could not be written: {exc}"
            _remember_refused(root, error, now=now)
            return _result("refused", approved=changed, recorded=recorded,
                           disagree=disagree, skipped=skipped, head=head,
                           error=error)
    _remember(root, head=head, patterns=_patterns_digest(cleaned),
              approved=changed, recorded=recorded, disagree=disagree, now=now)
    return _result("filled", approved=changed, recorded=recorded, disagree=disagree,
                   skipped=skipped, scanned=True, head=head)


# ------------------------------------------------------------------ helpers ---


def _load_config(root: Path):
    """The project configuration, through :func:`PC.load_config` — the one
    home (finding WR-flags-plan-21: the second, shadowing definition is
    gone)."""
    from .plan_checks import load_config

    return load_config(root)


def _current_approved(config) -> dict:
    """The file's ``[flags.approved]`` as parsed, ``repo`` included: the
    comparison sees the sub-tables the block writes (finding
    WR-flags-plan-15)."""
    data = getattr(config, "data", config)
    flags = data.get("flags", {}) if isinstance(data, dict) else {}
    approved = flags.get("approved", {}) if isinstance(flags, dict) else {}
    return dict(approved) if isinstance(approved, dict) else {}


def _keys_changed(current: dict, approved_new: dict) -> list[str]:
    keys = set(current) | set(approved_new)
    return sorted(key for key in keys if current.get(key) != approved_new.get(key))


def _decide_enabled(root: Path, cleaned: dict):
    """D11: ``enabled`` in ``[flags.approved]``. False when the proposal
    says false. Else, among the ``spec`` decisions stored ``approved`` whose
    ``accepted`` holds the proposal's ``decision`` and whose ``values`` hold
    ``flags``, the one settled last decides: true when the value is the
    proposal's ``source``, false for ``decline``. Otherwise the key is left
    out (``None``)."""
    if cleaned.get("enabled") is False:
        return False
    decision = str(cleaned.get("decision", "") or "")
    source = str(cleaned.get("source", "") or "")
    if not decision:
        return None
    from ..state.decisions import decisions_list

    best: tuple[str, object] | None = None
    for _qualified, record in decisions_list(root, kind="spec"):
        if str(record.get("status", "")) != "approved":
            continue
        accepted = record.get("accepted")
        if not isinstance(accepted, list) or decision not in accepted:
            continue
        values = record.get("values")
        if not isinstance(values, dict) or "flags" not in values:
            continue
        settled = str(record.get("settled", "") or "")
        # ``>=``: two decisions settled within the same second resolve to
        # the list's later one, the more recently settled (finding
        # WR-flags-plan-13's break that takes the first)
        if best is None or settled >= best[0]:
            best = (settled, values.get("flags"))
    if best is None:
        return None
    value = best[1]
    if value == "decline":
        return False
    return value == source


def _write_factory(root: Path, approved_new: dict, *,
                   now=None) -> tuple[list[str], str]:
    """D13's edit under the lock, with 5.3's proof; the comparison of the
    current table and the write hold one lock (plan 5.2, finding
    WR-flags-plan-15). Answers ``(changed, error)``: the keys changed and
    ``""`` when written or nothing to write, else the refusal's text. A
    busy store is raised, and :func:`fill` catches it by type."""
    from ..config import loads
    from ..state.store import StoreBusy, locked, write_via_tmp

    ft = root / ".factory" / "factory.toml"
    changed: list[str] = []
    try:
        with locked(root, "flush.lock"):
            config = _load_config(root)
            current = _current_approved(config)
            changed = _keys_changed(current, approved_new)
            if not changed:
                return [], ""
            text = ft.read_text(encoding="utf-8")
            new_text = _edited_text(text, approved_new)
            if new_text is None:
                return changed, M5
            proof = _proof(text, new_text, approved_new)
            if proof is not None:
                return changed, proof
            _ = loads(new_text, ft)
            write_via_tmp(ft, new_text.encode("utf-8"))
    except StoreBusy:
        raise
    except (OSError, ValueError) as exc:  # 5.1's fill row
        return changed, f"factory.toml could not be written: {exc}"
    return changed, ""


M5 = ("[flags.approved] is not a table of its own; remove the approved lines "
      "from [flags]")


def _edited_text(text: str, approved_new: dict) -> str | None:
    """The new file text (plan D13): the first ``[flags.approved...]``
    region replaced by the new block, later regions gone. Where no header
    region holds the value, an approved value inside ``[flags]`` — the
    whole table (``approved =``) or a dotted key of it
    (``approved.enabled =``) — is dropped and the block takes its place at
    the region position or the end of ``[flags]``, the one way a second
    ``[flags.approved]`` table does not arise (fact 4)."""
    lines = text.splitlines(keepends=True)
    block = _block(approved_new, "vsdd survey")

    def regions_of(rows: list[str]) -> list[tuple[int, int]]:
        regions: list[tuple[int, int]] = []
        index = 0
        while index < len(rows):
            if rows[index].lstrip().startswith("[flags.approved"):
                end = index + 1
                while end < len(rows):
                    stripped = rows[end].lstrip()
                    if stripped.startswith("[") and not stripped.startswith(
                            "[flags.approved"):
                        break
                    end += 1
                regions.append((index, end))
                index = end
            else:
                index += 1
        return regions

    regions = regions_of(lines)
    # an approved value line outside every region (inline or dotted) is the
    # old value too: it is dropped, wherever the block lands
    in_region = False
    in_flags = False
    drop: set[int] = set()
    for index, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith("["):
            in_region = stripped.startswith("[flags.approved")
            if not in_region:
                in_flags = stripped.startswith("[flags]") and \
                    not stripped.startswith("[flags.")
            continue
        if not in_region and in_flags and not stripped.startswith("#"):
            head_key = stripped.split("=", 1)[0].strip()
            if head_key == "approved" or head_key.startswith("approved."):
                drop.add(index)
    if drop:
        lines = [line for index, line in enumerate(lines) if index not in drop]
        regions = regions_of(lines)
    if regions:
        first_start, first_end = regions[0]
        other_starts = {start for start, _ in regions[1:]}
        out = lines[:first_start] + [block]
        walk = first_end
        while walk < len(lines):
            if walk in other_starts:
                for start, end in regions[1:]:
                    if start == walk:
                        walk = end
                        break
                continue
            out.append(lines[walk])
            walk += 1
        return "".join(out)
    appended = "".join(lines)
    if appended and not appended.endswith("\n"):
        appended += "\n"
    return appended + block


def _block(approved_new: dict, survey: str) -> str:
    """D13's block: the header, a comment naming the survey, the scalar and
    list keys in ``ST.KEYS`` order, then a sub-table for ``contracts`` and
    each ``repo.<name>``."""
    out: list[str] = ["[flags.approved]", f"# kept equal to the approved proposal by {survey}"]
    scalars = [key for key in (_row.name for _row in ST.KEYS)
               if key in approved_new and key not in ("contracts", "repo")]
    for key in scalars:
        out.append(f"{key} = {json.dumps(approved_new[key], ensure_ascii=False)}")
    contracts = approved_new.get("contracts")
    if isinstance(contracts, dict) and contracts:
        out.append("[flags.approved.contracts]")
        for name in sorted(contracts):
            out.append(f"{_toml_key(name)} = "
                       f"{json.dumps(contracts[name], ensure_ascii=False)}")
    repo = approved_new.get("repo")
    if isinstance(repo, dict):
        for name in sorted(repo):
            out.append(f"[flags.approved.repo.{_toml_key(str(name))}]")
            member = repo[name] or {}
            for key in sorted(member):
                out.append(f"{_toml_key(str(key))} = "
                           f"{json.dumps(member[key], ensure_ascii=False)}")
    out.append("")
    return "\n".join(out)


def _toml_key(name: str) -> str:
    if name and all(char.isalnum() or char in "_-" for char in name):
        return name
    return json.dumps(name, ensure_ascii=False)


def _proof(old: str, new: str, target: dict | None = None) -> str | None:
    """5.3: the new text parses; its parse is the old one but for
    ``flags.approved``, which is the ``target``; and every old line outside
    the region is there, in order. ``None`` when the proof holds."""
    try:
        parsed_old = tomllib.loads(old)
    except tomllib.TOMLDecodeError as exc:
        return f"the old factory.toml does not parse: {exc}"
    try:
        parsed_new = tomllib.loads(new)
    except tomllib.TOMLDecodeError as exc:
        return f"the new factory.toml does not parse: {exc}"
    without_old = {k: v for k, v in parsed_old.items() if k != "flags"}
    without_new = {k: v for k, v in parsed_new.items() if k != "flags"}
    old_flags = dict(parsed_old.get("flags", {}))
    new_flags = dict(parsed_new.get("flags", {}))
    old_flags.pop("approved", None)
    new_flags.pop("approved", None)
    if without_old != without_new or old_flags != new_flags:
        return "the edit would touch more than [flags.approved]"
    if target is not None and _approved_of(parsed_new) != target:
        return "the new [flags.approved] is not the approved proposal"
    if not _lines_outside_stand(old, new):
        return "the edit lost a line outside [flags.approved]"
    return None


def _approved_of(parsed_new: dict) -> dict:
    """The parsed new ``[flags.approved]``: what the target is compared
    with (5.3's proof)."""
    approved = parsed_new.get("flags", {}).get("approved", {})
    return dict(approved) if isinstance(approved, dict) else {}


def _lines_outside_stand(old: str, new: str) -> bool:
    """Every old line outside the ``[flags.approved...]`` regions stands in
    the new text, in order (5.3). Blank lines, comments and the one inline
    ``approved =`` assignment the edit may replace are no witnesses."""
    def outside(text: str) -> list[str]:
        rows: list[str] = []
        in_region = False
        for line in text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("["):
                in_region = stripped.startswith("[flags.approved")
            if not in_region:
                rows.append(line)
        return rows

    def witness(line: str) -> bool:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            return False
        head_key = stripped.split("=", 1)[0].strip()
        return not (head_key == "approved" or head_key.startswith("approved."))

    old_rows = [one for one in outside(old) if witness(one)]
    new_rows = [one for one in outside(new) if witness(one)]
    position = 0
    for line in old_rows:
        position = next((index for index in range(position, len(new_rows))
                         if new_rows[index] == line), -1)
        if position < 0:
            return False
        position += 1
    return True


def _patterns_digest(cleaned: dict) -> str:
    import hashlib

    payload = {
        "read": list(cleaned.get("read_patterns") or ()),
        "bypass": list(cleaned.get("bypass_patterns") or ()),
        "interface": list(cleaned.get("interface") or ()),
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]


def _head(root: Path) -> str:
    """The integration head, read through :func:`PC.integration_head`. A
    git fault is not swallowed here: it rises to :func:`fill`, and the fill
    is refused (finding WR-flags-plan-19)."""
    from ..config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
    except ConfigError:
        return ""  # the project configuration's own error: an empty head
    except (OSError, ValueError):
        return ""
    from .plan_checks import integration_head

    return integration_head(root, config)


def _known_keys(root: Path) -> set[str]:
    from ..state.catalogue import entries

    return {str(entry.frontmatter.get("id", "")) for entry in entries(root, "flag")
            if entry.readable}


def _scalar_text(value) -> str:
    """A captured fallback as the record's ``default``: the captured text
    as it stands (finding WR-flags-plan-5). The record storer's renderer
    quotes what the frontmatter reader would misread — a ``False`` or
    ``True`` the pattern captured among them — so the record's
    frontmatter stays readable and the default reads back as the text."""
    return str(value)


def _scan_keys(root: Path, config, head: str, cleaned: dict) -> tuple[dict[str, set], list[str]]:
    """D15: each key a read pattern finds, or a bypass pattern with the
    group ``key``, with the fallbacks its ``default`` group captures; the
    second answer carries the scan's problems — a stopped or failed scan is
    the ``refused`` state, never a quiet empty (5.1's fill row). A whole
    tree has no marked line; the scan of the head."""
    from . import story_checks as SCK

    found: dict[str, set] = {}
    if not head:
        return found, []
    reads = SCK.reads(root, config, rev=head)
    bypassed = SCK.bypasses(root, config, rev=head)
    problems = list(reads.problems) + list(bypassed.problems)
    for item in list(reads.items) + list(bypassed.items):
        if not item.key:
            continue
        found.setdefault(item.key, set()).add(item.fallback or "")
    return found, problems


def _remember_refused(root: Path, error: str, *, now=None) -> None:
    """The memory's ``refused`` (RESOLUTIONS-state P12): the refusal is
    remembered, so the status problem and F-REQUIRE's unmeasured name it;
    the next fill that is not refused writes ``refused: null``. The busy
    lock is never a caller: :func:`fill` catches :class:`StoreBusy` by
    type and answers refused before this is reached (finding
    WR-flags-plan-22)."""
    import datetime as _dt

    from ..state.store import locked, root_of, write_via_tmp

    if now is None:
        now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = Path(root_of(root)) / ".factory" / MEMORY
    current = memory(root)
    if not isinstance(current, dict) or not current:
        current = {"schema": 1}
    current["schema"] = 1
    current["refused"] = {"at": now, "error": str(error)[:200]}
    try:
        with locked(root, "flush.lock"):
            write_via_tmp(path, json.dumps(
                current, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    except (OSError, ValueError):  # the memory is a convenience
        pass


def _remember(root: Path, *, head: str, patterns: str, approved=None,
              recorded=None, disagree=None, now=None) -> None:
    """The memory under the lock (plan D12, D14): the last scan's head and
    the patterns' digest; a run that changes something merges into
    ``announce`` and stamps ``at``."""
    import datetime as _dt

    from ..state.store import locked, write_via_tmp

    if now is None:
        now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = root / ".factory" / MEMORY
    current = memory(root)
    if not current or not isinstance(current, dict):
        current = {"schema": 1}
    current["schema"] = 1
    current["refused"] = None
    announce = dict(current.get("announce") or {})
    announced = False
    if approved:
        announce["approved"] = list(approved)
        announced = True
    if recorded:
        earlier = list(announce.get("recorded") or [])
        more = int(announce.get("recorded_more") or 0)
        announce["recorded"] = (earlier + list(recorded))[:40]
        if len(recorded) > 40:
            more += len(recorded) - 40
        announce["recorded_more"] = more
        announced = True
    if disagree:
        announce["disagree"] = list(disagree)
        announced = True
    if announced or head or patterns:
        announce["at"] = now
    current["announce"] = announce
    if head:
        current["head"] = head
    if patterns:
        current["patterns"] = patterns
    current["disagree"] = list(disagree or current.get("disagree") or [])
    text = json.dumps(current, ensure_ascii=False, sort_keys=True)
    while len(text.encode("utf-8")) > _MEMORY_CAP and current.get("announce", {}).get(
            "recorded"):
        current["announce"]["recorded"] = current["announce"]["recorded"][1:-1]
        current["announce"]["recorded_more"] = int(
            current["announce"].get("recorded_more") or 0) + 1
        text = json.dumps(current, ensure_ascii=False, sort_keys=True)
    try:
        with locked(root, "flush.lock"):
            write_via_tmp(path, text.encode("utf-8"))
    except (OSError, ValueError):  # the memory is a convenience
        pass

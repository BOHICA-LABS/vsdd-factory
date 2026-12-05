"""The runner of the origin probe and the conformance facts, and the
``tested`` comparison (plan origin-proof.md 3.4, 3.5; RESOLUTIONS-proof.md
2.1, 2.6).

``runner.report`` builds every report; :func:`tested` compares the
``claude_version`` of the artifacts a release downloaded with the plugin's
``TESTED_THROUGH``. One retry per item; the exit codes are 0 (every item
passed), 1 (an item failed twice, or a try was not started), 2 (refused,
nothing made) and 130 (interrupted).
"""

from __future__ import annotations

import json
import os
import re
import secrets
import sys
import time
from pathlib import Path

from . import legs as legs_mod

#: A version of Claude Code, as ``C tested`` compares it (RP 2.1).
VERSION_RE = re.compile(r"\A\d+\.\d+\.\d+\Z")

#: The report's one home of the tier's name.
TIER = "origin"

#: The remedy for a try the total stopped (3.4: a refusal names its
#: remedy, and the report's row carries it).
TOTAL_REMEDY = "pass --total <more>"


def item_names(mode: str) -> tuple[str, ...]:
    """The names of a mode's items, in the page's order."""
    if mode == "probe":
        return legs_mod.LEG_NAMES
    from . import facts as facts_mod

    return facts_mod.fact_ids()


def _leg_of(mode: str, name: str):
    """The item's leg, keyed by the command's mode (WR-origin-proof-1):
    the probe's names are read from the leg table -- ``late`` among them,
    which no membership test in ``LEG_NAMES`` decides -- and the facts'
    from FT alone."""
    if mode == "probe":
        try:
            return legs_mod.leg_of(name)
        except KeyError:
            return None
    return None


def sessions_per_try(mode: str, name: str) -> int:
    """The most sessions one try of the item starts (RP 2.6's ``s``): the
    leg's own sessions, else the fact row's ``sessions`` (one home: the
    leg table and FT)."""
    leg = _leg_of(mode, name)
    if leg is not None:
        return len(leg.sessions)
    from . import facts as facts_mod

    return facts_mod.row(name).get("sessions", 1)


def item_minutes(mode: str, name: str) -> float:
    """One session's own minutes for the item: the leg's cap, or the
    facts' five (RP 2.6's table: ``own`` and ``own-agent`` take 5)."""
    leg = _leg_of(mode, name)
    if leg is not None:
        return float(leg.minutes)
    return 5.0


def item_dollars(mode: str, name: str) -> float:
    """The dollars one try of the item books at most (its sessions times
    the budget, the cap of 3.4's ``--total``)."""
    leg = _leg_of(mode, name)
    if leg is not None:
        return leg.budget_usd * len(leg.sessions)
    from . import facts as facts_mod

    return 0.5 * int(facts_mod.row(name).get("sessions", 1))


def refusal_problems(mode: str, names: list[str], args) -> list[str]:
    """R1 (plan 1.4): refused, exit 2, nothing made. ``tested`` applies no
    row of R1 (WG5-proof-2). Beside the built names, ``probe`` answers to
    the late leg ``late`` (ORCH-163), which no release's matrix runs. An
    unknown name is answered BEFORE the version query, and --assert-only
    asks for no version at all: a refusal of the names, and a replay of
    what is on disk, never run the caller's claude (the run's report,
    ORCH-417 and WR-origin-proof-3)."""
    problems: list[str] = []
    from tests.e2e import run as rn

    known = (*item_names(mode), "late") if mode == "probe" else item_names(mode)
    unknown = [name for name in names if name not in known]
    for name in unknown:
        problems.append(
            f"unknown {mode} name {name!r}: pass one or more of {', '.join(known)}"
        )
    if args.list:
        return problems
    if unknown:
        return problems
    if not getattr(args, "assert_only", False):
        # The claude version against the roster's floor.
        version = rn.claude_version(args.claude)
        if version is None:
            problems.append(f"`{args.claude} --version` printed no version: pass --claude <binary>")
        elif rn.version_tuple(version) < rn.version_tuple(rn.MIN_CLAUDE_CODE):
            problems.append(
                f"claude {version} is below the roster's min_claude_code {rn.MIN_CLAUDE_CODE}"
            )
    # Build drift, and the shipped workflow the probe runs.
    if mode == "probe":
        given = getattr(args, "plugin_source", "") or ""
        source = Path(given) if given else rn.plugin_source(args)
        if not (source / "workflows" / "spike.js").is_file():
            problems.append(
                f"the plugin holds no workflows/spike.js: {source}"
                ": land wf-spike-discover, or pass --plugin-source"
            )
        drifted = rn.build_drift()
        if drifted:
            problems.append(f"tools/build.py --check reports drift: {drifted}")
    # A --dir not empty is refused unless --assert-only judges what is
    # there; a --dir a shell would have to quote is refused outright
    # (plan 5.1: a space and é).
    directory = _chosen_dir(args)
    _dir_problems(directory, bool(args.assert_only), problems)
    if mode == "probe" and _wants_interactive(names) and not _has_tmux():
        problems.append(
            "the interactive leg needs tmux: run: "
            f"{_command_name(mode)} {' '.join(legs_mod.HEADLESS_LEGS)}"
        )
    return problems


def _dir_problems(directory: Path, assert_only: bool, problems: list[str]) -> None:
    """The --dir rows of R1: not empty (unless --assert-only), and one a
    shell would have to quote."""
    if " " in str(directory) or not str(directory).isascii():
        problems.append(
            f"the directory {str(directory)!r} has a space or a character beyond ASCII:"
            " pass a plain --dir"
        )
        return
    if directory.exists() and any(directory.iterdir()) and not assert_only:
        problems.append(
            f"the directory {directory} is not empty"
            ": pass an empty --dir, or --assert-only"
        )


def _chosen_dir(args) -> Path:
    """The --dir the command works on, resolved once (plan 5.1: a symlink
    is resolved here, so the slug and every reader see one path)."""
    raw = getattr(args, "dir", "") or ""
    if not raw:
        return _default_dir()
    return Path(raw).expanduser().resolve()


def _wants_interactive(names: list[str]) -> bool:
    return (not names) or ("interactive" in names)


def _command_name(mode: str) -> str:
    return "C probe" if mode == "probe" else "C facts"


def _default_dir() -> Path:
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    return Path.home() / ".cache" / "vsdd-factory" / "e2e" / f"origin-{stamp}-{secrets.token_hex(3)}"


def _has_tmux() -> bool:
    done = __import__("subprocess").run(["sh", "-c", "command -v tmux"],
                                        capture_output=True, text=True)
    return done.returncode == 0 and bool(done.stdout.strip())


def session_limits(within: float | None, per_try: list[float]) -> list[float]:
    """Each session's limit, by RP 2.6: rule 2's ``min(its own, (M - 2) //
    (2 * s))`` once per item, ``s`` the most sessions one try starts. The
    share is floored (the table's ``48 // 2`` form), never rounded up."""
    if within is None:
        return list(per_try)
    count = len(per_try)
    if count == 0:
        return []
    shared = (int(within) - 2) // (2 * count)
    if shared < 0:
        shared = 0
    return [min(float(own), float(shared)) for own in per_try]


def bounded(remaining: float, limits: list[float]) -> tuple[list[float], bool]:
    """Rule 3 and rule 1 applied where a try stands: the per-session caps
    and whether the try is started at all. ``remaining`` is the minutes
    left of the whole command."""
    if not limits:
        return [], True
    if remaining < len(limits) * limits[0]:
        return [], False
    caps = []
    left = remaining
    for limit in limits:
        cap = min(limit, left - 2.0)
        if cap < 1.0:
            return [], False
        caps.append(cap)
        left -= cap
    return caps, True


def main(mode: str, names: list[str], args) -> int:
    """One command: the items, the retries, the report. Returns the exit."""
    started = time.monotonic()
    problems = refusal_problems(mode, names, args)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 2
    if args.list:
        for name in item_names(mode):
            print(name)
        return 0
    from tests.e2e import run as rn

    directory = _chosen_dir(args)
    directory.mkdir(parents=True, exist_ok=True)
    chosen = list(names) or list(item_names(mode))
    selectable = (*item_names(mode), *(("late",) if mode == "probe" else ()))
    selected = [name for name in selectable if name in chosen]
    total = float(args.total) if args.total else None
    if args.assert_only:
        # 3.4: judge what is on disk; no session starts (WR-origin-proof-3)
        # and no claude runs: the report reads the version the tries'
        # run.json hold.
        items, failed, not_run = _assert_only(mode, selected, directory)
        report = make_report(mode, _stored_version(items), items, failed, not_run,
                             within=args.within, started=started)
        _write_report(directory, report)
        return _exit_of(report)
    version = rn.claude_version(args.claude) or ""
    items: list[dict] = []
    failed: list[str] = []
    not_run: list[dict] = []
    interrupted = False
    spend = 0.0  # one spend for the whole command (WR-origin-proof-4)
    try:
        for name in selected:
            if total is not None and spend + item_dollars(mode, name) > total:
                not_run.append({"name": name, "why": "total"})
                print(f"{name}: the command's dollars are spent: {TOTAL_REMEDY}",
                      file=sys.stderr)
                continue
            item = _one_item(mode, name, directory, args, version, started)
            items.append(item["item"])
            failed.extend(item["failed"])
            not_run.extend(item["not_run"])
            spend += item["spend"]
    except KeyboardInterrupt:
        interrupted = True
    report = make_report(mode, version, items, failed, not_run,
                         within=args.within, started=started)
    _write_report(directory, report)
    return 130 if interrupted else _exit_of(report)


def _one_item(mode: str, name: str, directory: Path, args, version: str,
              started: float) -> dict:
    """One item: up to two tries, the report's row, the not-run rows. The
    mode is the caller's (the probe's names carry ``late``, which is no
    leg of ``LEG_NAMES`` and no fact: the count lookup happens inside the
    guarded try, so an unknown name is a failed try, never a traceback
    (WR-origin-proof-1)."""
    tries: list[dict] = []
    not_run: list[dict] = []
    spend = 0.0
    try:
        count = sessions_per_try(mode, name)
        own = [item_minutes(mode, name)] * count
        limits = session_limits(_minutes(args.within), own)
    except Exception as exc:  # an unknowable item is played and fails
        row = {"dir": str(directory / name), "sessions": 0,
               "checks": [{"name": "played", "ok": False,
                           "text": f"not measurable: {type(exc).__name__}: {exc}"}],
               "found": "", "cause": "error"}
        return {"item": {"name": name, "ok": False, "tries": [row]},
                "failed": [name], "not_run": not_run, "spend": 0.0}
    for try_number in (1, 2):
        remaining = _remaining(args, started)
        caps, started_ok = bounded(remaining, limits)
        if not started_ok:
            not_run.append({"name": name, "why": "no_time"})
            break
        run_dir = directory / f"{name}.{try_number}"
        outcome = _guarded_run_once(mode, name, run_dir, args, version, caps)
        spend += outcome["dollars"]
        tries.append(dict(outcome["row"], ok=outcome["ok"]))
        if outcome["ok"]:
            break
    # The item's ok is its LAST try's (WR-origin-proof-4): a fail then a
    # pass passes, a pass then a fail fails; a try not started is a
    # failure of the item (RP 2.6, rule 3).
    ok = bool(tries) and tries[-1]["ok"] and not not_run
    item = {"name": name, "ok": ok, "tries": tries}
    return {"item": item, "failed": [] if ok else [name],
            "not_run": not_run, "spend": spend}


def _guarded_run_once(mode: str, name: str, run_dir: Path, args, version: str,
                      caps: list[float]) -> dict:
    """One try with its exception turned into a failed try: an item that
    raises leaves a row and a report, never a command without one
    (WR-origin-proof-2)."""
    try:
        return _run_once(mode, name, run_dir, args, version, caps)
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as exc:
        row = {"dir": str(run_dir), "sessions": 0,
               "checks": [{"name": "played", "ok": False,
                           "text": f"not measurable: {type(exc).__name__}: {exc}"}],
               "found": "", "cause": "error"}
        return {"ok": False, "row": row, "dollars": 0.0}


def _run_once(mode: str, name: str, run_dir: Path, args, version: str,
              caps: list[float]) -> dict:
    """One try of one item: the sessions, then the checks. The mode comes
    from the caller (WR-origin-proof-1): the probe's ``late`` plays a leg
    though the name is no leg of ``LEG_NAMES``."""
    if mode == "probe":
        from .player import play_leg

        return play_leg(name, run_dir, args, version, caps)
    from .player import play_fact

    return play_fact(name, run_dir, args, version, caps)


# --------------------------------------------------------------- assert-only


def _assert_only(mode: str, selected: list[str], directory: Path) -> tuple[list, list, list]:
    """Judge what earlier runs left on disk (3.4; plan 5.2): each
    ``<name>.<try>/`` is measured again, no session started -- each leg's
    own checks run over its project and each session's stored verdict
    (WR-origin-proof-3), each fact's judge over the log the run left. An
    item with no tries at all is failed with ``no_run``."""
    items: list[dict] = []
    failed: list[str] = []
    missed: list[dict] = []
    for name in selected:
        tries: list[dict] = []
        for try_dir in sorted(directory.glob(f"{name}.*")):
            if mode == "probe":
                row = _replayed_leg(name, try_dir)
            else:
                row = _replayed_fact(name, try_dir)
            ok = all(one["ok"] for one in row["checks"]) if row["checks"] else False
            tries.append(dict(row, ok=ok))
        if not tries:
            missed.append({"name": name, "why": "no_run"})
            items.append({"name": name, "ok": False, "tries": []})
            failed.append(name)
            continue
        ok = tries[-1]["ok"]
        items.append({"name": name, "ok": ok, "tries": tries})
        if not ok:
            failed.append(name)
    return items, failed, missed


def _replayed_leg(name: str, try_dir: Path) -> dict:
    """One leg's try, measured again from disk: the leg's checks run over
    the project, the launch records, the origin report and each stored
    verdict exactly as the play ran them."""
    from .player import replayed_checks

    record = _run_json_object(try_dir)
    attempts = [one for one in record.get("attempts", []) if isinstance(one, dict)]
    return {
        "dir": str(try_dir),
        "sessions": len(attempts),
        "checks": replayed_checks(name, try_dir, record),
        "found": "",
        "cause": "",
    }


def _stored_version(items: list[dict]) -> str:
    """The claude_version the tries' own ``run.json`` hold
    (WR-origin-proof-3 part 3): ``--assert-only`` asks for no version and
    reads what the play recorded."""
    for item in items:
        for try_row in item.get("tries") or []:
            data = _run_json_object(Path(try_row["dir"]))
            if data.get("claude_version"):
                return str(data["claude_version"])
    return ""


def _replayed_fact(name: str, try_dir: Path) -> dict:
    """One fact's try, measured again from disk: the row's judge over the
    log of the run, judged as ``play_fact`` judged it -- the world's
    ``found``, ``reload_text`` and project stand in the try's directory at
    play time (WR-origin-proof-3), and NO stored-verdict row is judged
    beside the judge, whose stored session is unmeasured by design."""
    from . import facts as facts_mod

    checks: list[dict] = []
    record = _run_json_object(try_dir)
    attempts = [one for one in record.get("attempts", []) if isinstance(one, dict)]
    try:
        stored = json.loads((try_dir / "fact-world.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stored = {}
    try:
        world = {"fact": name, "log": str(try_dir / "ofacts.log"),
                 "folder": "", "project": str(stored.get("project")
                                              or (try_dir / "project")),
                 "found": str(stored.get("found") or ""),
                 "reload_text": str(stored.get("reload_text") or ""),
                 "sessions": len(attempts)}
        world["folder"] = facts_mod.session_folder(world)
        log = facts_mod.read_log(world)
        judge = facts_mod.judge_of(name)
        result = judge(log, world["folder"], world)
        checks.append({"name": name, "ok": bool(result["ok"]),
                       "text": str(result.get("text", ""))})
    except Exception as exc:
        checks.append({"name": name, "ok": False,
                       "text": f"not measurable: {type(exc).__name__}: {exc}"})
    return {"dir": str(try_dir), "sessions": len(attempts), "checks": checks,
            "found": "", "cause": ""}


def _run_json_object(try_dir: Path) -> dict:
    from .. import origin_driver as od

    record = od._run_json(try_dir)
    return record if isinstance(record, dict) else {}


def _remaining(args, started: float) -> float:
    within = _minutes(args.within)
    if within is None:
        return 1e9
    return within - (time.monotonic() - started) / 60.0


def _minutes(within) -> float | None:
    return float(within) if within else None


def make_report(mode: str, version: str, items: list[dict], failed: list[str],
                not_run: list[dict], *, within=None, started: float | None = None) -> dict:
    """Every report of the command, built here and nowhere else. ``ok`` is
    false while an item was left unrun too, so the report never says ok
    beside an unrun row (WR-origin-proof-C1-4)."""
    return {
        "tier": TIER,
        "mode": mode,
        "ok": not failed and not not_run,
        "failed": failed,
        "not_run": not_run,
        "claude_version": version,
        "system": f"{os.uname().sysname.lower()}-{os.uname().machine}",
        "tested_through": _tested_through(),
        "totals": _totals(items, within, started),
        "items": items,
    }


def _totals(items: list[dict], within, started) -> dict:
    return {
        "items": len(items),
        "passed": sum(1 for one in items if one["ok"]),
        "within": within,
        "minutes": round((time.monotonic() - started) / 60.0, 1) if started else 0.0,
    }


def _tested_through() -> str:
    from vsdd.doctor import checks_origin

    return str(checks_origin.TESTED_THROUGH)


def _write_report(directory: Path, report: dict) -> None:
    from tests.e2e.probe import _atomic_write_json

    _atomic_write_json(Path(directory) / "report.json", report)


def _exit_of(report: dict) -> int:
    """0 when every item passed and none was left unrun; 1 when an item
    failed twice or a try was not started, for the total or the time
    (RP 2.6 rule 3); 2 and 130 are answered by the callers."""
    return 0 if report["ok"] and not report["not_run"] else 1


# ----------------------------------------------------------------- tested


def tested(dirs: list[Path], constant: str) -> dict:
    """The comparison of the artifacts' ``claude_version`` with the plugin's
    constant (RP 2.1): ``ok``, ``state`` (``equal``, ``differs``,
    ``unmeasured``), ``constant``, ``found`` (sorted by file),
    ``problems``."""
    problems: list[str] = []
    found: list[dict] = []
    broken = False
    constant_bad = not constant or not VERSION_RE.fullmatch(constant or "")
    for directory in dirs:
        path = Path(directory).resolve() if Path(directory).exists() else Path(directory)
        if not path.is_dir():
            problems.append(f"the directory {path} is not a directory: pass the artifact directory")
            broken = True
            continue
        for file in sorted(path.rglob("*")):
            if file.name not in ("run.json", "report.json") or not file.is_file():
                continue
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                problems.append(f"{file}: not a JSON object: the download's pattern is e2e-*")
                broken = True
                continue
            if not isinstance(data, dict):
                # A file of either name that is no JSON object -- [1, 2] --
                # is a problem of the state, unmeasured (RP 2.1's table;
                # WR-origin-proof-8): never skipped, never equal.
                problems.append(f"{file}: not a JSON object: the download's pattern is e2e-*")
                broken = True
                continue
            if "claude_version" not in data:
                continue  # a file of either name without the key is skipped
            value = data.get("claude_version")
            found.append({"file": str(file), "claude_version": "" if value is None else str(value)})
    if constant_bad:
        problems.append(
            "set the line in plugins/vsdd-factory/py/vsdd/doctor/checks_origin.py"
            ": tools/release.py prepare writes it"
        )
    if not found and not constant_bad:
        problems.append(
            "no run.json or report.json with a claude_version under "
            f"{[str(one) for one in dirs]}: the download's pattern is e2e-*"
        )
    found.sort(key=lambda one: one["file"])
    if constant_bad or not found or broken:
        return {"ok": False, "state": "unmeasured", "constant": constant,
                "found": found, "problems": problems}
    if not constant_bad:
        bad = [one for one in found if not VERSION_RE.fullmatch(one["claude_version"])
               or one["claude_version"] != constant]
        if bad:
            for one in bad:
                problems.append(
                    f"{one['file']}: claude_version {one['claude_version'] or '(empty)'}, "
                    f"the plugin names {constant}"
                )
            problems.append(
                "the end-to-end run used another Claude Code than the plugin was prepared "
                "with: update Claude Code to the version the run used, run "
                "tools/release.py prepare again for the version in plugin.json and merge "
                "it; or start release.yml by hand with skip_e2e"
            )
        else:
            return {"ok": True, "state": "equal", "constant": constant,
                    "found": found, "problems": []}
    return {"ok": False, "state": "differs", "constant": constant,
            "found": found, "problems": problems}

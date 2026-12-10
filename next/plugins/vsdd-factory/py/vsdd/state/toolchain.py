"""An approved toolchain applied to ``factory.toml`` (the widen plan's 3.3,
D9 and 5.4).

The toolchain file is the architect's ``.factory/specs/architecture/
toolchain.toml``, part of what the ``spec`` decision approves. The first
survey after that approval writes its values into the ``factory.toml`` keys
that are still unset. :func:`toolchain_plan` writes nothing;
:func:`toolchain_apply` places the values, measures the result and writes
nothing when the measurement fails (A5).

Neither function raises: every refusal comes back as ``state: "refused"``
with the reason in ``error``. Detected ``[paths]`` values are not unset
(decision D39, answer 2): an approved toolchain never supplies them.
"""

from __future__ import annotations

import json
import re
import tomllib
from datetime import date, datetime, time

from ..policy import load as _load_policy
from .store import StoreError, root_of

__all__: list[str] = []

#: The ``glob`` of the shipped ``[toolchain]`` policy row, read from
#: ``py/vsdd/policy/artifacts.toml`` — the one home of the path; the test T12
#: pins the two together.
TOOLCHAIN_REL = _load_policy("artifacts")["toolchain"]["glob"]

_BY_HAND = " set them by hand:"


def file_refusal(text: str) -> str:
    """The apply's own check of a toolchain file's shape (ORCH-199): ``""``
    when the apply would take the file's tables — whether a placement is
    owed is the plan's other answers — else the refusal, naming the key and
    the keys that exist for its table, and D9's whole-file word. One
    function: the apply, the write rule of the kind ``toolchain``,
    ``vsdd validate``, the status problem and :func:`recovered_commands` all
    read this one. Shape only (ORCH-450): the pair — ``test`` with
    ``test_report`` — is the empty repository's ask,
    :func:`green_minimum_refusal`, and every project's file is asked the
    report forms and the fuzz command's ``{seconds}`` hole (C1-1) here."""
    try:
        given = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return f"invalid TOML: {exc}"
    try:
        from ..config import SPECS

        _validate(given, SPECS)
    except _Refused as exc:
        return exc.message
    return ""


def _green_scoping(project) -> bool:
    """Whether the empty-repository minimum is asked of this project (ORCH-483):
    the minimum is an empty repository's first specification's ask, so it is
    not asked where a cycle is open whose record stores a baseline (the
    frame's own reading, :func:`surveys.feature.cycle_baseline`), where a
    standing ingest or import is in progress — its standing closure, written
    at its first survey, stands and is not ``closed`` — or where a baseline
    stands by :func:`surveys.feature.baseline_of` (a release, a closed
    standing ingest or import) — and, when none of them holds,
    ``factory.toml`` holds no test command. A store that cannot be read
    raises the store's own error, which names the file, to the caller: the
    rise is the answer, not ``False`` (co-final-product-17-C1-1, ruled way
    (b) — a check of the green minimum that passed over a damaged store in
    silence would be weaker than its base)."""
    try:
        from ..config import ConfigError, load as load_config
        from .cycles import STANDING, closure_read, cycles_open
        from .surveys.feature import baseline_of, cycle_baseline

        for record in cycles_open(project):
            if cycle_baseline(project, record):
                return False
        for name in ("import", "ingest"):
            closure = closure_read(project, STANDING, name, "") or {}
            if closure and str(closure.get("state", "")) != "closed":
                return False
        if baseline_of(project):
            return False
        data = getattr(load_config(_factory_path(project)), "data", {})
    except (ConfigError, OSError, ValueError, ImportError):
        return False
    commands = data.get("commands")
    return not (
        isinstance(commands, dict) and str(commands.get("test", "") or "").strip()
    )


def _holds_a_key(table: dict) -> bool:
    """Whether the table holds a value that is not a table, or a sub-table
    that holds one — a key in the TOML's own sense, so an empty
    ``[commands.env]`` and an empty ``[repo.paths]`` hold none
    (fix-packet-sections-r4-C2-1: judge the keys, not the tables; the
    spec's word stands, artifacts/toolchain.md's "tables with no key")."""
    return any(
        not isinstance(value, dict) or _holds_a_key(value)
        for value in table.values()
    )


def _states_command_or_path(given: dict) -> bool:
    """ORCH-484's ruling, way (A): whether the file states a command or a
    path key at all. A file that states none — every line a comment, or
    tables with no key, the skeleton as the tool stamps it — is read as the
    absent file's case everywhere the minimum is read; a file that states
    one key is judged whole. The keys are judged, not the tables, through
    :func:`_holds_a_key` at the top level and in each ``[[repo]]`` entry
    alike (fix-packet-sections-r4-C2-1)."""
    for table in ("commands", "paths"):
        section = given.get(table)
        if isinstance(section, dict) and _holds_a_key(section):
            return True
    repo = given.get("repo")
    if isinstance(repo, list):
        for entry in repo:
            if isinstance(entry, dict) and any(
                isinstance(entry.get(table), dict) and _holds_a_key(entry.get(table))
                for table in ("commands", "paths")
            ):
                return True
    return False


def green_minimum_refusal(project) -> str:
    """ORCH-374, part 4: what a toolchain file of an empty repository must
    hold, for the file that stands at the project's toolchain path. ``""``
    when the project is not asked (the scoping above), the file is absent
    or refused whole (the shape's own check already names that fault), it
    states no command and no path — the stamped skeleton, the absent file's
    case (ORCH-484's ruling, way (A), :func:`_states_command_or_path`) — or
    it supplies the four: ``[commands].test``, ``[commands].test_report``,
    a ``[paths].tests`` glob and a ``[paths].manifests`` name or glob
    (ORCH-585: the scaffold chore writes the first manifest, so an empty
    repository's file names it; ORCH-671, way (A): the fourth key counts as
    supplied where the configuration's own ``[paths].manifests`` holds a
    name or glob — the apply leaves a class the configuration holds as it
    stands). Else the refusal: the pair's sentence when
    one of the pair stands without the other — ORCH-450 moved the pair here,
    the empty repository's scope, out of the shape every project's file is
    asked — else the minimum naming the keys the file supplies less
    than."""
    if not _green_scoping(project):
        return ""
    root = root_of(project)
    try:
        text = (root / TOOLCHAIN_REL).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    if file_refusal(text):
        return ""
    try:
        given = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return ""
    if not _states_command_or_path(given):
        return ""
    given_commands = given.get("commands") or {}
    held = {
        key: value
        for key, value in given_commands.items()
        if isinstance(value, str) and value
    }
    for key in ("test", "test_report"):
        other = "test_report" if key == "test" else "test"
        if key in held and other not in held:
            # r3-C2-3: the pair is no whole-file refusal any more — the file
            # is never refused for the pair; the sentence carries the
            # minimum's own words.
            return (
                f"[commands].{other} is missing: test and test_report stand "
                "together or not at all; an empty repository's file states "
                "both; a project at its specification does not converge "
                "without them"
            )
    missing = [
        f"[commands].{key}"
        for key in ("test", "test_report")
        if key not in held
    ]
    tests = (given.get("paths") or {}).get("tests")
    if not (
        isinstance(tests, list)
        and any(isinstance(one, str) and one and ("*" in one or "." in one) for one in tests)
    ):
        missing.append("[paths].tests")
    manifests = (given.get("paths") or {}).get("manifests")
    file_names_one = (
        isinstance(manifests, list)
        and any(isinstance(one, str) and one for one in manifests)
    )
    if not file_names_one and not _configured_manifests(project):
        missing.append("[paths].manifests")
    if not missing:
        return ""
    why = ""
    if "[paths].manifests" in missing:
        why = ("; the scaffold chore writes the first manifest: "
               "name it under [paths].manifests")
    return (
        f"{TOOLCHAIN_REL} supplies less than an empty repository needs: "
        f"{', '.join(missing)}{why}; a project at its specification does not "
        "converge without them"
    )


def _configured_manifests(project) -> bool:
    """ORCH-671, way (A): whether the loaded configuration's
    ``[paths].manifests`` holds a name or glob — the reading
    :func:`state.status_readiness._empty` makes of a held class — beside the
    toolchain file's own fourth key. Where the configuration cannot be read,
    the class is held by nothing of it."""
    try:
        from ..config import ConfigError, load as load_config

        data = getattr(load_config(_factory_path(project)), "data", {})
    except (ConfigError, OSError, ValueError):
        return False
    section = data.get("paths") if isinstance(data, dict) else None
    held = section.get("manifests") if isinstance(section, dict) else None
    return isinstance(held, list) and any(
        isinstance(one, str) and one for one in held
    )


def green_minimum_absent_refusal(project) -> str:
    """ORCH-374, part 4, the absent file: the same scoping and the same
    three names, for a cycle whose toolchain file does not stand — the
    refusal the spec survey's close is held for (``surveys/spec.py``). By
    ORCH-484's ruling, way (A), the file as the tool stamps it — which
    states no command and no path — is the absent file's case here too:
    :func:`_states_command_or_path` judges it, the one function."""
    if not _green_scoping(project):
        return ""
    path = root_of(project) / TOOLCHAIN_REL
    if not path.exists():
        return (
            f"{TOOLCHAIN_REL} is absent: an empty repository's toolchain file "
            "states [commands].test, [commands].test_report, [paths].tests "
            "and [paths].manifests, and the specification does not converge "
            "without them"
        )
    try:
        given = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return ""  # unparsable: the shape's own check names that fault
    if _states_command_or_path(given):
        return ""  # a file that stands and states a key: judged whole
    return (
        f"{TOOLCHAIN_REL} states no command and no path: an empty "
        "repository's toolchain file states [commands].test, "
        "[commands].test_report, [paths].tests and [paths].manifests, and "
        "the specification does not converge without them"
    )


def recovered_commands(project) -> dict:
    """ORCH-181 and ORCH-199's one reader of the recovered lines: the
    ``[commands]`` lines of the toolchain file that the project
    configuration lacks, read through the apply's own check, so a line the
    apply would refuse is never printed as a line to set.

    Answers ``{state, error, commands, valid}``: ``state`` ``absent`` (no
    file, or one that does not parse — never a fault of the caller),
    ``refused`` (the apply's check refuses the file whole) or ``ok``;
    ``commands`` the ``(key, value)`` pairs of the keys that are unset, in
    the file's order, when the state is ``ok``; ``valid`` the file's
    well-formed ``[commands]`` pairs whatever the whole-file refusal — the
    hand remedy a status problem prints beside the refusal. Writes nothing;
    never raises for a file that is absent or unreadable."""
    path = root_of(project) / TOOLCHAIN_REL
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return _recovered("absent", "", [], [])
    refusal = file_refusal(text)
    if refusal:
        return _recovered("refused", refusal, [], _plain_pairs(text))
    try:
        data = _factory_data(project)
    except (ValueError, OSError):
        data = {}  # a configuration that does not load reads as all-unset
    commands = (data.get("commands") or {}) if isinstance(data, dict) else {}
    plain = _plain_pairs(text)
    pairs = [
        (key, value) for key, value in plain
        if str(commands.get(key, "") or "") == ""
    ]
    return _recovered("ok", "", pairs, plain)


def _factory_data(project) -> dict:
    from ..config import load as load_config

    config = load_config(_factory_path(project))
    return getattr(config, "data", config)


def command_lines(commands) -> list:
    """ORCH-181: one ``vsdd config set`` line per ``(key, value)`` pair, the
    value quoted so a POSIX shell — sh, bash and dash alike — takes it
    whole: :func:`shlex.quote` singles the value and spells an embedded
    single quote the shell's own way, so a double quote or a ``$`` inside a
    recovered line reaches the configuration untouched."""
    import shlex

    return [
        f"vsdd config set commands.{key} {shlex.quote(str(value))}"
        for key, value in commands
    ]


def commands_problem(root) -> dict | None:
    """ORCH-181, part 2: the ``commands_unset`` problem of status. It names
    every unset ``[commands]`` key a recovered toolchain line exists for —
    the gate's keys included, as before — and its fix prints the
    ``vsdd config set`` commands for those keys, through the one reader, in
    the place of the placeholders; a key with no recovered line keeps the
    placeholder's words. ``None`` when nothing is unset or the
    specification is not approved."""
    from ..config import ConfigError, load as load_config
    from .decisions import spec_approved

    try:
        config = load_config(_factory_path(root))
        data = getattr(config, "data", config)
    except (ConfigError, OSError, ValueError):
        return None
    section = data.get("commands") or {}
    if not isinstance(section, dict):
        section = {}
    approved, _why = spec_approved(root)
    if not approved:
        return None
    answer = recovered_commands(root)
    recovered: dict = {}
    if str(answer.get("state", "")) == "ok":
        recovered = {key: value for key, value in answer.get("commands", [])}
    missing = [key for key in ("test", "test_report") if not section.get(key)]
    missing += [key for key in recovered if key not in missing]
    if not missing:
        return None
    # ORCH-464: when the approved toolchain file's plan is pending, the
    # next survey that holds the run's lock applies its lines (ORCH-357),
    # so the keys it supplies are named and no `vsdd config set` command is
    # printed for them; the `run:` clause stays where no survey will apply
    # the file — a plan the apply refuses is toolchain_problem's remedy.
    supplied: list[str] = []
    try:
        plan = toolchain_plan(root)
    except Exception:
        plan = {}
    if str(plan.get("state", "")) == "pending":
        wanted = set(missing)
        supplied = [
            str(line.get("key", ""))
            for line in (plan.get("lines") or [])
            if str(line.get("table", "")) == "commands"
            and str(line.get("key", "")) in wanted
        ]
        supplied = [key for key in missing if key in supplied]
    # ORCH-181: the keys with no recovered line keep the placeholder's
    # words; the recovered set commands are a separate clause (`run: ...`),
    # every command parted by `; ` so no prose follows one.
    parts = []
    placeholders = [
        f"{key} = <the project's {key} command>"
        for key in missing if key not in recovered
    ]
    if placeholders:
        parts.append("add " + " and ".join(placeholders)
                     + " under [commands] in .factory/factory.toml")
    if supplied:
        parts.append("the approved toolchain file fills " + " and ".join(supplied)
                     + " at the next survey: nothing to type")
    lines = command_lines([(key, recovered[key]) for key in missing
                           if key in recovered and key not in supplied])
    if lines:
        parts.append("run: " + "; ".join(lines))
    owed = [key for key in missing if key not in supplied]
    if owed:
        text = f"[commands] has no {' and '.join(owed)}"
        if supplied:
            text += " (the approved toolchain file supplies " + " and ".join(supplied) + ")"
    elif supplied:
        text = (f"[commands] has no {' and '.join(missing)}"
                " (the approved toolchain file supplies them)")
    else:
        text = f"[commands] has no {' and '.join(missing)}"
    return {
        "code": "commands_unset",
        "text": text,
        "fix": "; ".join(parts)
        + "; a gate with no command still never reads as a pass",
    }


def toolchain_problem(root) -> dict | None:
    """ORCH-199, part 3: a toolchain file the apply would refuse is a
    problem of status — the reason (the key and the keys that exist, D9's
    whole-file word), the file, and the person's ``vsdd config set``
    commands for the lines that are valid. Absent, unparsable and
    applicable files are silent here."""
    path = root_of(root) / TOOLCHAIN_REL
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    refusal = file_refusal(text)
    if not refusal:
        return None
    valid = command_lines(recovered_commands(root).get("valid") or [])
    # One `vsdd config set` command per valid line, parted by `; `: pasted
    # as one line, the shell runs each command in turn (ORCH-199).
    remedy = "; ".join(valid)
    fix = (
        f"fix {TOOLCHAIN_REL} — set every key the configuration "
        "names, or drop the line that is not — or set the valid lines by "
        "hand: " + remedy
    ) if remedy else (
        f"fix {TOOLCHAIN_REL}: set every key the configuration "
        "names, or drop the line that is not"
    )
    return {
        "code": "toolchain_refused",
        "text": f"{TOOLCHAIN_REL} would be refused at the apply: {refusal}",
        "fix": fix,
    }


def _recovered(state: str, error: str, commands: list, valid: list) -> dict:
    return {"state": state, "error": error,
            "commands": list(commands), "valid": list(valid)}


def _plain_pairs(text: str) -> list:
    """The file's ``[commands]`` pairs but ``env``'s: a key of the loader's
    and a non-empty string value each, in the file's order."""
    try:
        given = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return []
    from ..config import SPECS

    section = given.get("commands")
    if not isinstance(section, dict):
        return []
    return [
        (str(key), value) for key, value in section.items()
        if key != "env" and key in SPECS["commands"]
        and isinstance(value, str) and value
    ]


def _plan(project, *, skip_approval: bool) -> dict:
    try:
        return _evaluate(project, skip_approval=skip_approval)
    except _Refused as exc:
        return _result("refused", exc.lines, exc.text, exc.message, exc.file)
    except StoreError as exc:
        return _result("refused", [], "", str(exc))
    except (tomllib.TOMLDecodeError, OSError, ValueError) as exc:
        return _result("refused", [], "", str(exc))


def toolchain_plan(project) -> dict:
    """Read the toolchain file and ``factory.toml`` and return the keys to
    set: ``state``, ``lines`` (``{table, key, value}`` each), ``text`` (the
    candidate text, when a placement was made) and ``error``. Writes
    nothing."""
    return _plan(project, skip_approval=False)


def planned_lines(project) -> dict:
    """The plan a packet prints (ORCH-358): :func:`toolchain_plan` with the
    approval gate read as the close's own state — at the ``spec`` close the
    decision is the one opening, so its unset keys are the lines the
    approval will write, and ``not_approved`` never answers. With
    ``skip_approval`` the reading also carries the held-back
    ``[paths].source`` row (ORCH-915 (X3), the row's note
    :data:`_WAITS_NOTE`): a source class that classes no file of the
    project yet stands in ``lines`` with that note, so the packet says that
    the line waits and why the catch-all init wrote stands; a reader that
    takes ``lines`` for the classes the approval will supply skips a row
    whose note is ``_WAITS_NOTE`` — the approval does not write that line.
    The state is ``refused``, ``none``, ``pending`` or ``current``."""
    return _plan(project, skip_approval=True)


def toolchain_apply(project) -> dict:
    """Place the planned keys into ``factory.toml`` under the lock and
    measure the result (5.4): the new text parses, equals the old parse with
    exactly the planned keys set, passes the loader and keeps every other old
    line in order. A measurement that fails writes nothing; the ``error``
    ends ``set them by hand:`` and ``text`` holds the candidate."""
    from .store import StoreBusy, locked, write_via_tmp

    try:
        with locked(project, "flush.lock"):
            plan = _evaluate(project)
            if plan["state"] != "pending":
                return plan
            path = _factory_path(project)
            old_text = path.read_text(encoding="utf-8")
            old_data = tomllib.loads(old_text)
            new_text = plan["text"]
            _measure(old_text, old_data, new_text, plan["lines"])
            write_via_tmp(path, new_text.encode("utf-8"))
            return _result("applied", plan["lines"], new_text, "",
                           waited=plan.get("waited") or (),
                           version_files_why=str(
                               plan.get("version_files_why") or ""))
    except StoreBusy:
        return _result("refused", [], "", "the flush lock is busy; try again shortly")
    except _Refused as exc:
        return _result("refused", exc.lines, exc.text, exc.message, exc.file)
    except StoreError as exc:
        return _result("refused", [], "", str(exc))
    except (tomllib.TOMLDecodeError, OSError, ValueError) as exc:
        return _result("refused", [], "", str(exc))


# ------------------------------------------------------------- evaluation ---


class _Refused(Exception):
    """One refusal: its message, the lines gathered so far, the candidate,
    and — ORCH-449, a refusal of the file's shape alone — the file the
    fault belongs to, the plan's error riding with it."""

    def __init__(self, message: str, lines=None, text: str = "", file: str = ""):
        super().__init__(message)
        self.message = message
        self.lines = list(lines or [])
        self.text = text
        self.file = file


#: ORCH-915 (X3), the plan's own waited sentence, and the note the
#: held-back row carries where the packets read the plan
#: (:func:`planned_lines`) — the packet a person approves by says that
#: ``[paths].source`` waits and why. The words say which file counts and
#: nothing that cannot come about (ORCH-1602, the ruling of 2026-12-08):
#: a regular file the planned globs name that no class above claims, read
#: as the walls read it, is what counts — a file in a nested repository
#: that no ``[[repo]]`` entry names, behind a link, or under ``.git`` or
#: ``.factory`` is of no class. At a hub the waited sentence carries the
#: member's clause beside them (:data:`_MEMBER_CLAUSE`); the note does
#: not.
_WAITED_SENTENCE = ("[paths].source waits: no regular file the planned "
                    "globs name that no class above claims, read as the "
                    "walls read it, is of the class yet; a file in a "
                    "nested repository that no [[repo]] entry names, "
                    "behind a link, or under .git or .factory is of no "
                    "class; the catch-all init wrote stands until one "
                    "exists")
_WAITS_NOTE = ("waits: no regular file the planned globs name that no "
               "class above claims, read as the walls read it, is of the "
               "class yet; a file in a nested repository that no [[repo]] "
               "entry names, behind a link, or under .git or .factory is "
               "of no class; the catch-all init wrote stands until one "
               "exists")
_MEMBER_CLAUSE = ("; a member that is a repository of its own without "
                  "[paths] of its own reads the hub's table from its own "
                  "root")


def _result(state: str, lines, text: str, error: str, file: str = "",
            waited=(), version_files_why: str = "") -> dict:
    answer = {"state": state, "lines": list(lines), "text": text, "error": error}
    if waited:
        # ORCH-915 (iii): the plan's own line a person reads — the
        # application holds the source line back and the catch-all stands
        # until the class classes a file. A plan that only waits reads
        # current, so this rides outside `lines`.
        answer["waited"] = list(waited)
    if version_files_why:
        # (T2, co-final-product-396-C2-1): the why of the by-code version
        # line rides the key of its own — `waited` holds the [paths].source
        # sentence alone, as on the base — so the status's readiness names
        # no fix that cannot come about.
        answer["version_files_why"] = version_files_why
    if file:
        answer["file"] = file
    return answer


def _factory_path(project):
    return root_of(project) / ".factory" / "factory.toml"


def _evaluate(project, *, skip_approval: bool = False) -> dict:
    """The plan: 3.3's refusal cases in table order, then the unset keys.
    With ``skip_approval`` the approval gate is not asked (the packet's
    reading, :func:`planned_lines`)."""
    from ..config import ConfigError, load as load_config
    from .decisions import spec_approved
    from .digests import spec_file_set

    if TOOLCHAIN_REL not in spec_file_set(project):
        return _result("none", [], "", "")
    toolchain_text = (root_of(project) / TOOLCHAIN_REL).read_text(encoding="utf-8")
    refusal = file_refusal(toolchain_text)
    if refusal:
        # The apply's own check, read through :func:`file_refusal` (ORCH-199:
        # one check, not a copy); D9 refuses the file whole. The fault alone
        # rides here (ORCH-449), the file with it, so a reader of the plan's
        # error can name the file — the one refusal that carries it; the
        # lock, hub and factory.toml refusals do not.
        raise _Refused(refusal, file=TOOLCHAIN_REL)
    given = tomllib.loads(toolchain_text)
    _read_dot_slash_of_given(given)

    if not skip_approval:
        approved, reason = spec_approved(project)
        if not approved:
            return _result("not_approved", [], "",
                           reason or "the specification is not approved")

    path = _factory_path(project)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise _Refused(f"{path}: cannot be read: {exc}") from exc
    try:
        config = load_config(path)
    except ConfigError as exc:
        raise _Refused(str(exc)) from exc
    data = getattr(config, "data", config)
    pending = _unset_lines(data, given)
    from .. import hub as vh

    hub = vh.is_hub(config)
    # ORCH-644, the plan's checkpoint: where the release's version files
    # stand unconfigured and a manifest the toolchain names holds a version
    # the release's own readers can write, the key is set by code, and the
    # plan's line says so. Where the answer is not one, nothing is set.
    # (T1, ORCH-2062): at a hub nothing is set by code — every member's
    # view takes the hub's top-level [release] table whole, and a manifest
    # of the hub's root need not stand in a member's repository; the
    # version files are a person's to name, per member.
    if hub:
        version_line, version_why = None, ""
    else:
        version_line, version_why = _version_files_line(
            root_of(project), data, given)
    # ORCH-915 (iii), at the application: the line that would take the
    # place of init's catch-all is held back while the class it names
    # classes no file of the project — the invariant that the source wall
    # of the callers denied source is never opened by a source class that
    # classes none. Nothing is refused, the catch-all stands, every other
    # line applies as today, and the first survey after a file of the class
    # exists applies the line (surveys.settle._apply_toolchain asks the
    # application at every survey of a frame with a lock). A held-back line
    # makes no plan pending by itself: a plan that only waits reads
    # current, or every survey would write again.
    waited: list[str] = []
    kept: list[dict] = []
    # ORCH-1602: the waited sentence carries the member's clause at a hub
    # alone — the member that is a repository of its own without [paths] of
    # its own reads the hub's table from its own root — where at a single
    # project the sentence carries no word of a member.
    # the planned [paths] as a whole: the loaded table with every planned
    # line's value set — the precedence of [_product] reads this table, so
    # a source glob whose files a class of higher precedence claims classes
    # no file (the ruling's test: a source glob that matches test files
    # alone)
    planned_paths = dict(data.get("paths") or {})
    for item in pending:
        if item.get("table") == "paths" and not item.get("repo"):
            planned_paths[str(item.get("key", ""))] = list(item["value"])
    for item in pending:
        if (item.get("table") == "paths" and item.get("key") == "source"
                and item.get("note")
                and not _classes_a_file(project, item["value"], data,
                                        planned_paths)):
            waited.append(_WAITED_SENTENCE + (_MEMBER_CLAUSE if hub else ""))
            if skip_approval:
                # ORCH-915 (X3), the confirm's finding (a): the packet a
                # person approves by still shows the row, a note of its own
                # naming the wait — the plan holds the line back, the
                # packet says so. toolchain_plan and toolchain_apply keep
                # holding it back (skip_approval False), and a plan that
                # only waits still reads current.
                kept.append(dict(item, note=_WAITS_NOTE))
            continue
        kept.append(item)
    pending = kept
    # ORCH-644, the version line's placement (co-final-product-396-C1-3):
    # the line enters the plan only where the candidate with it still
    # measures — a placement that would double the key (the empty line
    # carrying a trailing comment, a spaced or a multi-line empty array)
    # leaves the key out and says why, every other planned line with it
    # unchanged.
    if version_line is not None:
        if _version_places(text, pending, version_line):
            pending.append(version_line)
        else:
            version_line, version_why = None, \
                "the key cannot be placed by code; set it by hand"
    version_note = ""
    if version_line is None and version_why:
        # ORCH-644, the plan's answer says why no version file was set: the
        # sentence rides the why's own key (co-final-product-396-C2-1), the
        # plan's `waited` holding the [paths].source sentence alone, as on
        # the base.
        version_note = f"release.version_files is not set by code: {version_why}"
    hub_groups = _entry_groups(data, given)
    if not hub and hub_groups:
        raise _Refused("the toolchain file names [[repo]] entries; this project is not a hub")
    for group in hub_groups:
        for item in group["items"]:
            pending.append(dict(item, repo=group["name"]))
    if not pending:
        return _result("current", [], "", "", waited=waited,
                       version_files_why=version_note)
    candidate = _candidate(text, _top_pending(pending))
    if hub_groups:
        candidate = _entry_candidate(candidate, hub_groups)
    return _result("pending", pending, candidate, "", waited=waited,
                   version_files_why=version_note)


def _top_pending(pending: list[dict]) -> list[dict]:
    """The rows aimed at the top level, in their order."""
    return [item for item in pending if not item.get("repo")]


def _validate(given: dict, SPECS: dict) -> None:
    """D9: ``[commands]`` (the loader's keys, and ``env``, a table of
    strings) and ``[paths]`` (the loader's keys); ``[flags]`` is
    ``flags-core``'s and is skipped; any other top-level key refuses. The
    planned lines are :func:`_unset_lines`'s, over the keys that survive this
    check, so it gathers nothing itself. Beyond the keys, shape only (the
    pair is the empty repository's ask, :func:`green_minimum_refusal`,
    ORCH-450): a ``*_report`` value carries its report's form, and a
    ``[paths].tests`` glob is no bare directory's name (ORCH-358, ORCH-374)."""
    for table in ("commands", "paths"):
        _check_table(table, given.get(table), SPECS)
    for planned in given.get("repo") or []:
        if not isinstance(planned, dict):
            raise _Refused("[[repo]] of the toolchain file must be a table")
        name = planned.get("name")
        if not isinstance(name, str) or not name:
            raise _Refused("[[repo]] of the toolchain file needs a name")
        for table in ("commands", "paths"):
            _check_table(table, planned.get(table), SPECS)
    from ..config import absolute_path_faults, path_class_fault, paths_sentence

    # fix-toolchain-source-catch-all-C2-1, widened by ORCH-915 (i): a
    # [paths] value that is no glob relative to the project's root (an
    # absolute path; an empty value; one led by a blank; a variable; a
    # tilde; a scheme; a path that climbs out of the project) classes no
    # file — and where the class is `source` an application over init's
    # catch-all opens the source wall of the callers denied source. The
    # predicate's one home is config.py, shared with the loader's seat; the
    # refusal names the key, the value's kind — and the entry, where it is
    # a member's — and never the value (D33-21: the sentence is printed in
    # two packets a person approves by). The file is refused whole (D9).
    faults = absolute_path_faults(given)
    if faults:
        entry, key = faults[0]
        section = given.get("paths") if not entry else next(
            (one.get("paths") for one in given.get("repo") or []
             if isinstance(one, dict) and str(one.get("name", "")) == entry),
            {},
        )
        members = section.get(key) if isinstance(section, dict) else None
        kinds = [
            path_class_fault(one)
            for one in (members if isinstance(members, list) else [members])
        ]
        kind = next((one for one in kinds if one), "an absolute path")
        where = f"[[repo]] {entry}: [paths].{key}" if entry else f"[paths].{key}"
        raise _Refused(paths_sentence(where, kind))
    for key in given:
        if key not in ("commands", "paths", "flags", "repo"):
            raise _Refused(f"the toolchain file carries the top-level key {key!r}")
    _validate_commands(given.get("commands") or {})
    _check_fuzz_hole(given)
    tests = (given.get("paths") or {}).get("tests")
    if isinstance(tests, list):
        for value in tests:
            if isinstance(value, str) and "*" not in value and "." not in value:
                raise _Refused(
                    f"[paths].tests holds {value!r}, which matches no file: "
                    "a glob is relative to the worktree's root and ** takes "
                    "everything below a directory; the file is refused whole (D9)"
                )


#: The report form each ``*_report`` key holds, as the loader reads it
#: (``gatelib.report_relative``, ``baseline.sarif_relative``).
_REPORT_FORMS = {
    "test_report": "junit:<path>",
    "lint_report": "sarif:<path>",
    "format_report": "sarif:<path>",
    "scan_report": "sarif:<path>",
}


def refused_at_application(noun: str, project, error: str) -> str:
    """ORCH-358: the one home of the sentence both frames print for a
    refused toolchain file — ``the <noun> would be refused at its
    application: <file>: <fault>``. The plan's error is the fault alone
    (ORCH-449), so the file's name is added here, and the words are
    scrubbed and clipped as the packet's lines are. The ingest frame's row
    (:func:`surveys.row_ingest_packet.recovered_toolchain`) calls it with
    the ``recovered toolchain``, the spec frame's close
    (:func:`surveys.spec.close_detail`) with the ``toolchain file`` — each
    frame's own noun."""
    from .packets import _clip_bytes, _scrub

    words = (
        f"the {noun} would be refused at its application: {TOOLCHAIN_REL}: {error}"
    )
    return _clip_bytes(_scrub(words, root_of(project)))


def _validate_commands(commands: dict) -> None:
    """ORCH-358's report-form check over the file's own ``[commands]`` keys
    — the pair is the empty repository's ask, :func:`green_minimum_refusal`
    (ORCH-450), so this stays shape-only. Two sentences: a value without
    the form's prefix is a command under a report key; a value with the
    prefix whose path is not relative inside the worktree is the path's own
    fault. Each refusal names its key and keeps D9's whole-file word."""
    for key, form in _REPORT_FORMS.items():
        value = commands.get(key)
        if not isinstance(value, str) or not value:
            continue
        prefix = form[: form.index("<")]
        if not value.startswith(prefix):
            bare = key[: -len("_report")]
            raise _Refused(
                f"[commands].{key} must be {form}: a report key holds where "
                f"the report is written, not the command: put the command "
                f"under `{bare}`; the file is refused whole (D9)"
            )
        path = value[len(prefix):]
        if not path or path.startswith("/") or ".." in path.split("/"):
            raise _Refused(
                f"[commands].{key} holds {value}: the report's path must be "
                "relative inside the worktree; the file is refused whole (D9)"
            )


def _check_fuzz_hole(given: dict) -> None:
    """C1-1: the loader's one rule over the file's own fuzz commands, read
    where the file is read, so that ``vsdd validate`` and the
    specification's gate answer what the apply would. The rule's one home is
    ``config._check_placeholders`` — its placeholder sentence, the list
    never copied here — and it is asked of the top level and of every
    ``[[repo]]`` entry, the places the loader reads them. A non-empty
    ``fuzz`` without the ``{seconds}`` hole refuses the file whole (D9)."""
    from ..config import ConfigError, _check_placeholders

    data = {
        "commands": given.get("commands") or {},
        "component": [],
        "repo": [
            entry for entry in (given.get("repo") or []) if isinstance(entry, dict)
        ],
    }
    try:
        _check_placeholders(data)
    except ConfigError as exc:
        raise _Refused(f"{exc}; the file is refused whole (D9)") from exc


def _shape_kind(value: object) -> str:
    """The KIND of a ``[paths]`` value that is no list of strings, for the
    shape check's sentence (ORCH-916): the sentence names the kind and
    never the value, which can hold the project's absolute path a person
    approves the packet by (D33-21) — the form of co-final-product-71's
    refusals. A list's kind names the member that is no string. TOML's
    date and time values are kinds too (a date, a date and time, a time);
    :class:`~datetime.datetime` is asked before :class:`~datetime.date`,
    which it subclasses. The last line is kept for a value tomllib cannot
    write, that no test reaches."""
    if isinstance(value, bool):
        return "a boolean"
    if isinstance(value, (int, float)):
        return "a number"
    if isinstance(value, str):
        return "a string"
    if isinstance(value, list):
        for one in value:
            if not isinstance(one, str):
                return "a list that holds " + _shape_kind(one)
        return "a list"
    if isinstance(value, dict):
        return "a table"
    if isinstance(value, datetime):
        return "a date and time"
    if isinstance(value, date):
        return "a date"
    if isinstance(value, time):
        return "a time"
    return type(value).__name__


def _check_table(table: str, section, SPECS: dict) -> None:
    """D9's shapes of one planned table, top level or ``[[repo]]`` entry."""
    if section is None:
        return
    if not isinstance(section, dict):
        raise _Refused(f"[{table}] must be a table")
    known = SPECS[table]
    for key, value in section.items():
        if table == "commands" and key == "env":
            if not isinstance(value, dict) or not all(
                isinstance(item, str) for item in value.values()
            ):
                raise _Refused("[commands.env] must be a table of strings")
            continue
        if key not in known:
            # The refusal names the key and the keys that exist for the
            # table, and D9's word: the file is refused whole (ORCH-199).
            raise _Refused(
                f"[{table}].{key} is not a key of the project configuration; "
                f"the keys of [{table}] are {', '.join(known)}; "
                "the file is refused whole (D9)"
            )
        if table == "commands" and not isinstance(value, str):
            raise _Refused(f"[commands].{key} must be a string, got {value!r}")
        if table == "paths" and (
            not isinstance(value, list) or not all(isinstance(item, str) for item in value)
        ):
            # ORCH-916: the kind it got, never the value (D33-21).
            raise _Refused(
                f"[paths].{key} must be a list of strings, got {_shape_kind(value)}"
            )


def _read_dot_slash_of_given(given: dict) -> None:
    """ORCH-915 (ii) at this seat: a leading ``./``, however often, is read
    away from every ``[paths]`` member — the top level and a ``[[repo]]``
    entry's override — with the loader's own
    :func:`vsdd.config.read_dot_slash_away`, so the planned value is the
    plain form ``./tally/**`` classes: the applied file's line is what the
    loader reads, and a plan of the applied file reads current instead of
    rewriting the same bytes in a loop."""
    from ..config import read_dot_slash_away

    tables = [given.get("paths")]
    tables += [
        entry.get("paths")
        for entry in (given.get("repo") or [])
        if isinstance(entry, dict)
    ]
    for table in tables:
        if not isinstance(table, dict):
            continue
        for key, value in table.items():
            if isinstance(value, list):
                table[key] = [
                    read_dot_slash_away(one) if isinstance(one, str) else one
                    for one in value
                ]


def _unset_lines(data: dict, given: dict) -> list[dict]:
    """The planned lines whose ``factory.toml`` value is unset (D9): absent
    or ``""`` for a command, absent or ``[]`` for a path class, and for an
    ``env`` key only absent — a person's empty env value is a set value, the
    loaded configuration already fills defaults over the other shapes. A
    value the toolchain leaves empty plans nothing, and a detected path class
    is set, never overridden — the catch-all ``["**"]`` init writes for the
    class ``source`` alone excepted: no detected value, the toolchain's line
    replaces it (ORCH-440)."""
    pending: list[dict] = []
    commands = data.get("commands") or {}
    paths = data.get("paths") or {}
    env = commands.get("env") if isinstance(commands.get("env"), dict) else {}
    given_commands = given.get("commands") or {}
    given_env = (
        given_commands.get("env") if isinstance(given_commands.get("env"), dict) else {}
    )
    for key, value in given_commands.items():
        if key == "env":
            continue
        if isinstance(value, str) and value and str(commands.get(key, "")) == "":
            pending.append({"table": "commands", "key": key, "value": value})
    for key, value in given_env.items():
        if isinstance(value, str) and value and key not in env:
            pending.append({"table": "commands.env", "key": key, "value": value})
    for key, value in given.get("paths", {}).items():
        if not (isinstance(value, list) and value):
            continue
        held = list(paths.get(key) or [])
        if not held:
            pending.append({"table": "paths", "key": key, "value": value})
        elif key == "source" and held == ["**"] and list(value) != ["**"]:
            # ORCH-440, the ruling's part 1: the catch-all is no detected
            # value — it is what init writes when it found NO source folder,
            # so for the class `source` alone it counts as unset and the
            # toolchain's line replaces it in place; every other set value
            # stays as D39's answer 2 says. A toolchain file whose own
            # [paths].source is the catch-all replaces nothing: the value
            # equal, nothing is planned (r4-C1-2), or every plan would
            # rewrite the same bytes and never read current.
            pending.append({
                "table": "paths", "key": key, "value": value,
                "note": "replaces the catch-all init wrote",
            })
    return pending


#: (T4, ORCH-2063) the wait both seats of the by-code set say before a
#: first release — the first release's version is the release's own.
#: Public: the release's start imports it (co-final-product-396-r2-C1-4).
FIRST_RELEASE_WHY = "the first release's version is not taken from a " \
                    "manifest by code"


def _manifest_value(root, entry: dict) -> str:
    """The version value one candidate holds in the working tree, read by
    the release's own reader — ``""`` where nothing can be read or read as
    a version (the plan's seat compares it against the newest released
    version, (N5) of the second pass)."""
    from pathlib import Path

    from ..gates.release_files import ReleaseFileError, read_version

    try:
        text = (Path(root) / str(entry.get("path", ""))).read_text(
            encoding="utf-8")
        return str(read_version(text, entry))
    except (OSError, UnicodeDecodeError, ValueError, ReleaseFileError):
        return ""


def _version_files_line(root, data: dict, given: dict) -> tuple[dict | None, str]:
    """ORCH-644's by-code line of the plan's checkpoint, ``(line, why)``: a
    ``release.version_files`` line when the key stands empty — it holds no
    value, the empty list being what ``vsdd init`` writes (and what a
    person's emptied hand leaves: an emptied list reads as unset), and a
    person's set value is never replaced — and the manifest the toolchain
    names (its ``[paths].manifests``) holds, alone of its kind, a version
    the release's own readers can write. A manifest with a dynamic
    version, or two candidates, sets nothing and says why. The set waits
    before a first release (T4, ORCH-2063): no released cycle stands and
    the open cycle names no baseline, the first release's version being
    the release's own. A manifest whose version stands above the newest
    released version is left alone with its why said ((N5)): no file of a
    person's is written down to a lower version by a key they did not
    set."""
    from ..gates.release import first_release_waits, newest_released, \
        version_above
    from .detection import version_files

    if list((data.get("release") or {}).get("version_files") or ()):
        return None, ""
    named = [one for one in (given.get("paths") or {}).get("manifests") or ()
             if isinstance(one, str) and one]
    if not named:
        return None, ""
    if first_release_waits(root):
        return None, FIRST_RELEASE_WHY
    entries, why = version_files(root, named)
    if not entries:
        return None, why
    newest = newest_released(root)
    if newest:
        value = _manifest_value(root, entries[0])
        if value and version_above(value, newest):
            return None, (f"the manifest's version {value} is above the "
                          f"newest released version {newest}: the file is "
                          "left alone")
    return ({
        "table": "release", "key": "version_files", "value": entries,
        "note": "set by code: "
                + f"{entries[0]['path']} holds the version the release writes",
    }, "")


def _version_places(text: str, pending: list[dict],
                    version_line: dict) -> bool:
    """Whether the candidate that carries the by-code version line still
    measures (co-final-product-396-C1-3): the placed text must parse, equal
    the old parse with exactly the planned keys set, pass the loader and
    keep every other old line in order (:func:`_measure`'s guarantee)."""
    rows = [item for item in pending if not item.get("repo")] + [version_line]
    try:
        _measure(text, tomllib.loads(text), _candidate(text, rows), rows)
    except _Refused:
        return False
    return True


def set_version_files(project, *, reader=None) -> dict:
    """ORCH-644, the release's start: the by-code write of
    ``release.version_files`` when the key stands empty and the manifest the
    configuration's own ``[paths].manifests`` names holds a version the
    release's own readers can write. The one measured, locked write the
    by-code detection has — the new text parses, equals the old parse with
    the one key set, passes the loader and keeps every other old line in
    order (:func:`toolchain_apply`'s guarantee). Answers ``applied`` with
    the entry set, ``current`` with the why when the answer is not one, and
    ``refused`` with the fault; nothing here gates the release that called
    it, the key standing empty lawfully. ``reader`` is
    :func:`..state.detection.version_files`'s own: the release's start reads
    the candidates at the approved commit, the working tree being the
    plan's checkpoint's ground alone."""
    from .detection import version_files
    from .store import StoreBusy, locked, write_via_tmp

    path = _factory_path(project)
    try:
        with locked(project, "flush.lock"):
            old_text = path.read_text(encoding="utf-8")
            old_data = tomllib.loads(old_text)
            if list((old_data.get("release") or {}).get("version_files") or ()):
                return {"state": "current", "entry": None, "why": ""}
            from ..hub import is_hub as _is_hub

            if _is_hub(old_data):
                # (T1, ORCH-2062): at a hub nothing is set by code — the
                # version files are a person's to name, per member — and
                # the answer carries no why.
                return {"state": "current", "entry": None, "why": ""}
            manifests = list((old_data.get("paths") or {}).get("manifests") or ())
            entries, why = version_files(root_of(project), manifests, reader=reader)
            if not entries:
                return {"state": "current", "entry": None, "why": why}
            item = {"table": "release", "key": "version_files", "value": entries}
            new_text = _candidate(old_text, [item])
            _measure(old_text, old_data, new_text, [item])
            write_via_tmp(path, new_text.encode("utf-8"))
            return {"state": "applied", "entry": entries[0], "why": ""}
    except StoreBusy:
        return {"state": "refused", "entry": None, "error": "the flush lock is busy"}
    except _Refused as exc:
        return {"state": "refused", "entry": None, "error": exc.message}
    except (tomllib.TOMLDecodeError, OSError, ValueError, StoreError) as exc:
        return {"state": "refused", "entry": None, "error": str(exc)}


def _entry_groups(data: dict, given: dict) -> list[dict]:
    """The hub's planned entries (3.9): each ``[[repo]]`` table of the
    toolchain file against its entry of the configuration, the unset keys
    measured as the top level's. ``[{"name", "items"}]``, one group an
    entry with plans; an entry named by no ``[[repo]]`` table of the
    configuration is a refusal."""
    planned_entries = given.get("repo") or []
    if not planned_entries:
        return []
    entries = [row for row in (data.get("repo") or []) if isinstance(row, dict)]
    groups = []
    for planned in planned_entries:
        name = planned.get("name", "")
        entry = next((row for row in entries if str(row.get("name", "")) == name), None)
        if entry is None:
            raise _Refused(f"[[repo]] of the toolchain file names no entry {name!r}")
        items: list[dict] = []
        commands = entry.get("commands") or {}
        paths = entry.get("paths") or {}
        given_commands = planned.get("commands") or {}
        given_env = (
            given_commands.get("env") if isinstance(given_commands.get("env"), dict) else {}
        )
        for key, value in given_commands.items():
            if key == "env":
                continue
            if isinstance(value, str) and value and str(commands.get(key, "")) == "":
                items.append({"table": "commands", "key": key, "value": value})
        for key, value in given_env.items():
            env = commands.get("env") if isinstance(commands.get("env"), dict) else {}
            if isinstance(value, str) and value and key not in env:
                items.append({"table": "commands.env", "key": key, "value": value})
        for key, value in (planned.get("paths") or {}).items():
            if isinstance(value, list) and value and not list(paths.get(key) or []):
                items.append({"table": "paths", "key": key, "value": value})
        if items:
            groups.append({"name": name, "items": items})
    return groups


# -------------------------------------------------------------- placement ---

#: An unset line in a region: ``<key> = ""`` or ``<key> = []`` (5.4).


def _render_value(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(_render_value(item) for item in value) + "]"
    if isinstance(value, dict):
        # an inline table in TOML's own grammar (ORCH-644: the by-code
        # release.version_files line holds tables of its own): `key = value`
        # pairs, never the JSON colon
        return "{ " + ", ".join(
            f"{key} = {_render_value(one)}" for key, one in value.items()) + " }"
    return json.dumps(value, ensure_ascii=False)


def _unset_line_re(item: dict) -> re.Pattern:
    if item["table"] == "commands.env":
        # An env key is unset only when absent (D9): no line of it is ever
        # replaced, the value goes in after the region's last non-blank line.
        return re.compile(r"(?!)")
    unset = r'(?:""|\[\])'
    if item["table"] == "paths" and item["key"] == "source":
        # ORCH-440: the catch-all line init wrote is the unset line of the
        # class `source`, its value replaced in place — and, ORCH-915 (ii),
        # so is the person's `["./**"]` spelling of it: the loader reads
        # `./**` as `**`, the catch-all's own value.
        unset = r'(?:""|\[\]|\["\*\*"\]|\["\./\*\*"\])'
    return re.compile(
        rf"(?P<indent>\s*){re.escape(item['key'])}\s*=\s*{unset}\s*$"
    )


def _candidate(text: str, pending: list[dict]) -> str:
    """The new text with every planned key placed by 5.4's grammar: the value
    replaces an unset line's value; a key with no line goes after the
    region's last non-blank line; a missing table is appended."""
    rows = text.split("\n")
    appended: list[str] = []
    seen_heads: set[str] = set()
    for item in pending:
        head = f"[{item['table']}]"
        start = next((i for i, row in enumerate(rows) if row.strip() == head), None)
        if start is None:
            if head not in seen_heads:
                appended.extend(["", head])
                seen_heads.add(head)
            appended.append(f"{item['key']} = {_render_value(item['value'])}")
            continue
        rows = _place_one(rows, start, item)
    return "\n".join(rows + appended) if appended else "\n".join(rows)


def _place_one(rows: list[str], start: int, item: dict) -> list[str]:
    """One key into the region that opens at ``start``: a set value replaces
    the unset line; with no line of its key, it goes after the region's last
    non-blank line."""
    end = start + 1
    while end < len(rows) and not rows[end].startswith("["):
        end += 1
    pattern = _unset_line_re(item)
    last_non_blank = start
    for index in range(start + 1, end):
        if rows[index].strip():
            last_non_blank = index
        match = pattern.match(rows[index])
        if match:
            indent = match.group("indent")
            rows[index] = f"{indent}{item['key']} = {_render_value(item['value'])}"
            return rows
    indent = ""
    if rows[last_non_blank].strip():
        line = rows[last_non_blank]
        indent = line[: len(line) - len(line.lstrip())]
    rows.insert(last_non_blank + 1, f"{indent}{item['key']} = {_render_value(item['value'])}")
    return rows


# --------------------------------------------------- placement in an entry ---

_HEADS = ("[commands]", "[paths]", "[flags]", "[repo]")


def _entry_region(rows: list[str], name: str) -> tuple[int, int] | None:
    """The ``(start, end)`` rows of the ``[[repo]]`` entry whose ``name``
    line matches; ``end`` is the next ``[[repo]]`` or top-level table head,
    past the entry's own ``[repo.<section>]`` sub-tables (WR-hub-state-18)."""
    start = None
    for index, row in enumerate(rows):
        stripped = row.strip()
        if stripped == "[[repo]]":
            if start is not None and _region_name(rows[start:index]) == name:
                return start, index
            start = index
            continue
        if start is None or not stripped.startswith("["):
            continue
        if stripped.startswith("[repo."):
            continue  # a sub-table of the entry: inside its region
        if _region_name(rows[start:index]) == name:
            return start, index
        start = None  # the entry's region ended unmatched at this head
    if start is not None and _region_name(rows[start:]) == name:
        return start, len(rows)
    return None


def _region_name(rows: list[str]) -> str:
    import json as _json

    for row in rows:
        matched = re.match(r'\s*name\s*=\s*("(?:[^"\\]|\\.)*")', row)
        if matched:
            try:
                return str(_json.loads(matched.group(1)))
            except Exception:
                continue
    return ""


def _split_inline(inner: str) -> list[str]:
    """The top-level ``k = v`` parts of an inline table's interior."""
    parts: list[str] = []
    depth = 0
    quote = ""
    buf: list[str] = []
    for ch in inner:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = ""
            continue
        if ch in "\"'":
            quote = ch
            buf.append(ch)
            continue
        if ch in "{[(":
            depth += 1
            buf.append(ch)
            continue
        if ch in "}]":
            depth -= 1
            buf.append(ch)
            continue
        if ch == "(":
            depth += 1
            buf.append(ch)
            continue
        if ch == ")" and depth:
            depth -= 1
            buf.append(ch)
            continue
        if ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    if "".join(buf).strip():
        parts.append("".join(buf))
    return parts


def _inline_set(line: str, key: str, value) -> str:
    """The inline table of ``line`` with ``key`` set to ``value``."""
    head, _, tail = line.partition("{")
    inner, _, _sep = tail.rpartition("}")
    parts = [part for part in (one.strip() for one in _split_inline(inner)) if part]
    kept = []
    for part in parts:
        part_key = part.split("=", 1)[0].strip()
        if part_key != key:
            kept.append(part)
    kept.append(f"{key} = {_render_value(value)}")
    indent = line[: len(line) - len(line.lstrip())]
    glue = ", ".join(kept)
    name = head.strip()
    return f"{indent}{name} {{ {glue} }}"


def _entry_place(rows: list[str], start: int, end: int, item: dict) -> list[str]:
    """One key into the entry's block: an unset inline key's value replaced,
    a new key into the section's inline table, or a new inline table line
    after the block's last non-blank line (5.4's rule, inside the entry)."""
    section, _, sub = item["table"].partition(".")
    if sub == "env":
        return _entry_place_env(rows, start, end, item)
    key = item["key"]
    pattern = _unset_line_re(item)
    inline_last = None
    header_last = None
    last_non_blank = start
    for index in range(start + 1, end):
        row = rows[index]
        stripped = row.strip()
        if stripped:
            last_non_blank = index
        if stripped == f"[repo.{section}]" and header_last is None:
            header_last = index
        if stripped.startswith("[") and index > start:
            continue
        if re.match(rf"\s*{re.escape(section)}\s*=\s*\{{", row):
            inline_last = index
        if pattern.match(row):
            indent = pattern.match(row).group("indent")
            rows[index] = f"{indent}{key} = {_render_value(item['value'])}"
            return rows
    if header_last is not None:
        after = header_last + 1
        while after < end and not rows[after].strip():
            after += 1
        rows.insert(after, f"{key} = {_render_value(item['value'])}")
        return rows
    if inline_last is not None:
        rows[inline_last] = _inline_set(rows[inline_last], key, item["value"])
        return rows
    line = rows[last_non_blank]
    indent = line[: len(line) - len(line.lstrip())]
    rows.insert(
        last_non_blank + 1,
        f"{indent}{section} = {{ {key} = {_render_value(item['value'])} }}",
    )
    return rows


def _entry_place_env(rows: list[str], start: int, end: int, item: dict) -> list[str]:
    """One ``commands.env`` key inside the entry: the unset key replaced
    under ``[repo.commands.env]``, a key into the env inline of
    ``[repo.commands]`` or of the entry's inline ``commands`` table."""
    key = item["key"]
    for index in range(start + 1, end):
        if rows[index].strip() == "[repo.commands.env]":
            matched = _unset_line_re(item).match(rows[index + 1]) if index + 1 < end else None
            if matched:
                indent = matched.group("indent")
                rows[index + 1] = f"{indent}{key} = {_render_value(item['value'])}"
                return rows
            rows.insert(index + 1, f"{key} = {_render_value(item['value'])}")
            return rows
    for index in range(start + 1, end):
        if rows[index].strip() == "[repo.commands]":
            rows.insert(index + 1, f"env = {{ {key} = {_render_value(item['value'])} }}")
            return rows
    for index in range(start + 1, end):
        if re.match(r"\s*commands\s*=\s*\{", rows[index]):
            rows[index] = _inline_env_set(rows[index], key, item["value"])
            return rows
    raise _Refused(
        f"the entry holds no [commands] to place {key!r} in; write the table by hand"
    )


def _inline_env_set(line: str, key: str, value) -> str:
    """The inline ``commands = { ... }`` line with ``key`` set in its
    ``env`` inline table."""
    head, _, tail = line.partition("{")
    inner, _, _sep = tail.rpartition("}")
    env_key = ""
    env_part = ""
    parts = []
    for one in _split_inline(inner):
        stripped = one.strip()
        if not stripped:
            continue
        name = stripped.split("=", 1)[0].strip()
        parts.append((name, stripped))
        if name == "env":
            env_key, env_part = name, stripped
    if env_key:
        inner_env = env_part.partition("{")[2].rpartition("}")[0]
        env_parts = [one.strip() for one in _split_inline(inner_env) if one.strip()]
        env_parts = [
            one for one in env_parts if one.split("=", 1)[0].strip() != key
        ]
        env_parts.append(f"{key} = {_render_value(value)}")
        new_env = "env = { " + ", ".join(env_parts) + " }"
        new_parts = [stripped for name, stripped in parts if name != "env"]
        new_parts.append(new_env)
    else:
        new_parts = [stripped for _name, stripped in parts]
        new_parts.append(f"env = {{ {key} = {_render_value(value)} }}")
    indent = line[: len(line) - len(line.lstrip())]
    glue = ", ".join(new_parts)
    return f"{indent}{head.strip()}{{ {glue} }}}}"




def _entry_candidate(text: str, groups: list[dict]) -> str:
    """The new text with every planned entry key placed in its entry's
    block: the inline table's unset key replaced, a key added to it, or the
    section's inline table added (5.4's grammar, inside ``[[repo]]``)."""
    rows = text.split("\n")
    for group in groups:
        for item in group["items"]:
            region = _entry_region(rows, group["name"])
            if region is None:
                raise _Refused(
                    f"[[repo]] of factory.toml names no entry {group['name']!r} to place"
                )
            start, end = region
            rows = _entry_place(rows, start, end, item)
    return "\n".join(rows)


# ------------------------------------------------------------ measurement ---


def _by_hand(pending: list[dict]) -> str:
    """The by-hand clause with the planned keys named (WR-hub-state-18)."""
    keys = ", ".join(
        (f"[[repo]] {p.get('repo')}: " if p.get("repo") else "")
        + f"[{p.get('table', '')}] {p.get('key', '')}"
        for p in pending
    )
    return f"{_BY_HAND} {keys}" if keys else _BY_HAND


def _measure(old_text: str, old_data: dict, new_text: str, pending: list[dict]) -> None:
    """5.4's guarantee, measured: the new text parses, equals the old parse
    with exactly the planned keys set, passes the loader, and keeps every
    other old line in order."""
    from ..config import ConfigError, loads as load_config

    try:
        new_data = tomllib.loads(new_text)
    except tomllib.TOMLDecodeError as exc:
        raise _Refused(f"the placed text does not parse: {exc};{_by_hand(pending)}", pending, new_text)
    if new_data != _expected(old_data, pending):
        raise _Refused(
            "the placed text does not equal the old parse with exactly the planned keys set;"
            + _by_hand(pending),
            pending,
            new_text,
        )
    try:
        load_config(new_text)
    except ConfigError as exc:
        raise _Refused(f"the placed text does not load: {exc};{_by_hand(pending)}", pending, new_text)
    _lines_kept(old_text, new_text, pending, new_text)


def _expected(old_data: dict, pending: list[dict]) -> dict:
    import copy

    expected = copy.deepcopy(old_data)
    for item in pending:
        repo = item.get("repo", "")
        if repo:
            entry = next(
                one for one in expected.get("repo", []) if one.get("name") == repo
            )
            target = entry
        else:
            target = expected
        for part in item["table"].split("."):
            target = target.setdefault(part, {})
        target[item["key"]] = item["value"]
    return expected


def _inline_rows(old_text: str, pending: list[dict], sections: list[str]) -> set[int]:
    """The old rows an entry's inline rewrite replaced: the section's inline
    line inside a group's entry, whose keys the placement sets (5.4's keep
    holds of every other line)."""
    rows = old_text.split("\n")
    exempt: set[int] = set()
    for name in sorted({item["repo"] for item in pending if item.get("repo")}):
        region = _entry_region(rows, name)
        if region is None:
            continue
        start, end = region
        for index in range(start + 1, end):
            if any(
                re.match(rf"\s*{re.escape(section)}\s*=\s*\{{", rows[index])
                for section in sections
            ):
                exempt.add(index)
    return exempt


def _lines_kept(old_text: str, new_text: str, pending: list[dict], candidate: str) -> None:
    """Every old line other than the replaced unset lines — blank ones
    aside — appears in the new text, in order."""
    patterns = [_unset_line_re(item) for item in pending if not item.get("repo")]
    inline_sections = sorted(
        {item["table"].split(".")[0] for item in pending if item.get("repo")}
    )
    exempt = _inline_rows(old_text, pending, inline_sections)
    kept = [
        line
        for index, line in enumerate(old_text.split("\n"))
        if line.strip() and index not in exempt
        and not any(pattern.match(line) for pattern in patterns)
    ]
    position = 0
    rows = new_text.split("\n")
    for line in kept:
        found = next(
            (index for index in range(position, len(rows)) if rows[index] == line), None
        )
        if found is None:
            raise _Refused(
                "an old line of factory.toml is gone or out of order;" + _BY_HAND,
                pending,
                candidate,
            )
        position = found + 1


def _name_pruned_start(root, start) -> bool:
    """ORCH-1071, the prune's name reason: a part of the start's path below
    the project's root is named ``.git`` or ``.factory``.
    co-final-product-283-C2-1: the reason holds inside a member that is a
    repository of its own as everywhere — the member's read never lifts it
    (a start inside the member's ``.git`` or state directory classes
    nothing, as at a single project)."""
    try:
        relative = start.relative_to(root)
    except ValueError:
        return True
    return any(part in (".git", ".factory") for part in relative.parts)


def _nested_worktree_start(root, start) -> bool:
    """ORCH-1071, the prune's nested-worktree reason: a folder on the way
    from the project's root — below it — holds a ``.git`` entry of any
    kind (a linked worktree's is a file). The one reason the member's read
    lifts, where that folder is a ``[[repo]]`` entry's own root
    (:func:`_within_a_member_repo_folder`)."""
    import os

    folder = start if start.is_dir() else start.parent
    while folder != root:
        if os.path.exists(os.path.join(folder, ".git")):
            return True
        if folder == folder.parent:
            break
        folder = folder.parent
    return False


def _linked_start(root, start) -> bool:
    """ORCH-1071, the round's confirmation: whether the start's path passes
    THROUGH a symbolic link on the way from the project's root — a link
    among the folders between the root and the start. The ruling of
    01:41 on 2026-12-07 forbids the hold-back to follow a link, whatever
    it names, and a start reached through one walks the linked tree's own
    files, which no glob of the project's root judges for a caller's read:
    it is passed over, as an entry of a listing is. The start's own link is
    the walk's skip of linked starts; here every folder on the way is
    asked."""
    import os

    try:
        relative = start.relative_to(root)
    except ValueError:
        return True
    here = root
    for part in relative.parts[:-1]:
        here = here / part
        if os.path.islink(here):
            return True
    return False


def _member_folders(root, data) -> frozenset:
    """ORCH-1444, the ruling of 2026-12-07: the hub's member folders, as
    relative parts tuples, that are read where they are repositories of
    their own — named by the ``[[repo]]`` entries' raw paths and validated
    by the hub's own reading (:func:`vsdd.hub.member_dir`); an entry whose
    path the hub refuses is skipped, a status problem and no path-class
    fault (WR-hub-state-7). Compared by the raw parts: the walk's own
    paths are unresolved, and a folder reached through a symbolic link is
    the walk's pass-over, whatever it names."""
    from pathlib import Path

    from ..hub import HubError, entries, member_dir

    folders = set()
    for entry in entries(data):
        try:
            member_dir(root, entry)
        except (HubError, RuntimeError, OSError, ValueError):
            continue
        parts = tuple(Path(str(entry.get("path", "") or "")).parts)
        if parts:
            folders.add(parts)
    return frozenset(folders)


def _within_a_member_repo_folder(root, start, members) -> bool:
    """ORCH-1444: whether the start stands inside a member folder that is
    a repository of its own — asked the walls' own way, by the nearest
    ancestor of the start that holds a ``.git`` of any kind (the reading
    :func:`vsdd.project.path_class` gives a member's file: the worktree
    that holds the path): it is the member's root exactly when a
    ``[[repo]]`` entry names it. A nested repository below the member's
    root that no entry names holds the start nearer than the member and
    keeps the ORCH-1071 prune standing."""
    import os

    folder = start if start.is_dir() else start.parent
    try:
        parts = tuple(os.path.relpath(str(folder), str(root)).split(os.sep))
    except ValueError:
        return False
    for depth in range(len(parts), 0, -1):
        holder = os.path.join(str(root), *parts[:depth])
        if os.path.exists(os.path.join(holder, ".git")):
            return parts[:depth] in members
    return False


def _classes_a_file(project, globs, data, planned) -> bool:
    """ORCH-915 (iii), the ruling's ask: whether the planned ``[paths]`` as
    a whole, with the precedence of ``[_product]``, classes a file of the
    project ``source`` — asked of the files, as the judgment reads it: a
    file is of the class when ``vsdd.project.path_class`` (S1's one
    precedence resolver) answers ``source`` for it under a configuration
    whose ``[paths]`` is the planned table (``planned`` carries it, the
    source class taken from ``globs``). A glob that matches only files
    which a class of higher precedence claims classes no file, and the
    line is held back. The plain match of the globs is the pre-filter (a
    file no glob matches as written classes nothing); the walk from each
    glob's literal stem prunes git's folder, the state directory and
    nested worktrees, and ends at the first file of the class. A literal
    stem that names an existing file (a glob with no wildcard part) is
    judged directly (co-final-product-71-C1-1), and a folder that cannot
    be read is skipped: the class waits, nothing is refused.

    ORCH-998, the cost: the precedence is asked once — the globs of the
    classes above ``source`` in ``[_product].precedence``, read from the
    precedence's one home (:func:`vsdd.project.compiled_class_globs`,
    which :func:`vsdd.project.path_class` reads too) against the synthetic
    configuration and compiled —
    and each file the source globs match is judged against those alone:
    ``source`` is the precedence's last class, so a file no class above
    claims and a source glob matches is of the class, the answer
    ``path_class`` gives a file at a time (the walk prunes every folder
    that is a worktree of its own save a member of the hub's own, below,
    so a file it judges stands under the project's root or under a
    member, where the member's view governs). At a hub the per-file
    judgment stands: there path_class reads the member's view of the
    configuration it is handed, which the one compilation cannot see.

    ORCH-1071, the ruling of 01:41 on 2026-12-07: a start that stands
    inside git's folder, inside the state directory or inside a folder
    that is a worktree of its own classes nothing, as an entry of a
    listing already does — the prune's two reasons asked of the start's
    own path, the name reason (a part of it below the root named ``.git``
    or ``.factory``) holding inside a member that is a repository of its
    own as everywhere (co-final-product-283-C2-1); and a symbolic link is
    passed over, whatever it names — never asked and never followed — so a
    class whose only entries are links classes no file and its line waits.
    A start whose path passes through a link is passed over with them (the
    round's confirmation: :func:`_linked_start` asks every folder on the
    way).

    ORCH-1444, the ruling of 2026-12-07, as the check of 2026-12-08 bounds
    it: at a hub the walk reads a member that is a repository of its own
    under the hub — the one folder a ``.git`` of any kind holds that the
    ``[[repo]]`` entry names — and its files are judged as the read walls
    judge a member's file (:func:`vsdd.project.path_class`, the walls' one
    reader: the member's view of the configuration governs and the path is
    read from the member's own worktree root), so the hold-back and the
    walls agree on what a class holds at a hub. The member's read lifts
    the prune's nested-worktree reason alone — a start whose nearest
    ``.git``-holder is the member's own root is read there where it is
    pruned nowhere else (co-final-product-283-C2-1) — and the plain match
    of the globs as written is the gate of every file, a member's
    included: a member's file counts where a planned glob as written
    (hub-relative) names it AND the judgment answers ``source`` — the
    member's view's own classes claim it there, and the walk's stem ends
    above a part that holds a wildcard mark or a backslash (ORCH-1452: the
    backslash is a character of a folder's name, matched literally, so the
    stem stops before it and the pre-filter finds the folder the way the
    walls do). A member whose folder is a folder of the hub's own tree is
    walked as before, and a nested worktree that is no member's classes
    nothing as before."""
    import os

    from ..globs import glob_regex
    from ..project import compiled_class_globs, path_class

    root = root_of(project)
    root_str = str(root)
    synthetic = dict(data)
    synthetic["paths"] = dict(planned)
    synthetic["paths"]["source"] = list(globs)
    regexes = [glob_regex(str(one)) for one in globs]
    above: list = [
        rows for _name, rows in compiled_class_globs("source", synthetic)
    ]
    hub = str(
        ((data.get("project") or {}).get("layout", "") or "")
        if isinstance(data, dict) else ""
    ) == "hub"
    # ORCH-1444: the member folders the walk reads where they are
    # repositories of their own under the hub; empty for a single project
    # and for a hub whose [[repo]] entries the hub's own reading refuses.
    members = _member_folders(root, data) if hub else frozenset()
    starts = set()
    for one in globs:
        parts = []
        for part in str(one).split("/"):
            if any(mark in part for mark in "*?[{\\"):
                # ORCH-1452: a backslash is a character of a folder's name
                # (matched literally), as the marks are — a part that holds
                # one ends the stem, the walk starts above it, and the
                # literal pre-filter finds the folder the way the walls do.
                break
            if part and part not in (".", ".."):
                parts.append(part)
        starts.add(root.joinpath(*parts) if parts else root)
    if root in starts:
        starts = {root}
    for start in sorted(starts):
        if start.is_symlink():
            # ORCH-1071: a symbolic link is passed over, whatever it names
            # — never asked, never followed (a literal stem that is a link
            # too).
            continue
        if _linked_start(root, start):
            # ORCH-1071, the round's confirmation: a start whose path
            # passes through a symbolic link is followed nowhere — a link
            # is never followed, whatever it names.
            continue
        if _name_pruned_start(root, start) or (
            _nested_worktree_start(root, start) and not (
                members and _within_a_member_repo_folder(root, start, members)
            )
        ):
            # ORCH-1071: a start inside git's folder, the state directory
            # or a nested worktree classes nothing, as an entry of a
            # listing already does. The name reason holds inside a member
            # that is a repository of its own as everywhere
            # (co-final-product-283-C2-1); the member's read lifts the
            # nested-worktree reason alone — and only where the nearest
            # .git-holder is a [[repo]] entry's own root (ORCH-1444): the
            # member's tree is read, the walls' way.
            continue
        if not start.is_dir():
            # co-final-product-71-C1-1 (1): a glob with no wildcard part is
            # its own literal stem — when that names an existing file, the
            # file is judged directly (the regex pre-filter, then the
            # class), so a source class that classes one existing file is
            # not held back for ever with a waited line that lies.
            stem_relative = os.path.relpath(str(start), root_str)
            if (start.is_file()
                    and any(regex.fullmatch(stem_relative)
                            for regex in regexes)
                    and path_class(str(start), root=root,
                                   config=synthetic) == "source"):
                return True
            continue
        stack = [str(start)]
        while stack:
            here = stack.pop()
            try:
                with os.scandir(here) as entries:
                    listed = list(entries)
            except OSError:
                # co-final-product-71-C1-1 (2): a folder that cannot be read
                # is skipped — the class waits rather than the plan being
                # refused, and no path of the machine rides into the error.
                continue
            for entry in listed:
                if entry.is_symlink():
                    # ORCH-1071: a symbolic link is passed over, whatever
                    # it names — never asked and never followed.
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if entry.name in (".git", ".factory"):
                        continue
                    if os.path.exists(os.path.join(entry.path, ".git")):
                        # ORCH-1071: a folder that is a worktree or a
                        # repository of its own classes nothing — except
                        # the hub's own member (ORCH-1444): where the
                        # folder is a [[repo]] entry's own root the walk
                        # reads the member's tree.
                        if not (members and tuple(
                            os.path.relpath(entry.path, root_str)
                            .split(os.sep)
                        ) in members):
                            continue
                    stack.append(entry.path)
                    continue
                if not entry.is_file(follow_symlinks=False):
                    # ORCH-1342: an entry that is no regular file — a FIFO, a
                    # socket, a device — classes nothing, as the literal
                    # stem's is_file asks; a class whose only entries are
                    # special files classes no file and its line waits.
                    continue
                relative = os.path.relpath(entry.path, root_str)
                if not any(
                    regex.fullmatch(relative) for regex in regexes
                ):
                    continue
                if hub:
                    # ORCH-998, the hub's corner: the member's view of the
                    # configuration governs there, and the view is read
                    # per file — the walls' own reading of the file
                    # (ORCH-1444), a member's root among the parts or the
                    # hub's own.
                    of_the_class = path_class(
                        entry.path, root=root, config=synthetic
                    ) == "source"
                else:
                    # ORCH-998: the precedence asked once — a file the
                    # source globs match is of the class where no class
                    # above claims it.
                    of_the_class = not any(
                        regex.fullmatch(relative)
                        for row in above
                        for regex in row
                    )
                if of_the_class:
                    return True
    return False

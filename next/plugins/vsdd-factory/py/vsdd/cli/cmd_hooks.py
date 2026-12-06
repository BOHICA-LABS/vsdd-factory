"""``vsdd hooks selftest`` (plan 3.4; [[command:hooks-selftest]]).

Runs every gate's blocking case through the installed launcher and confirms it
blocks with its tag. The cases are the gate module's own ``SELFTEST_CASES``
when it defines them, else the gate's rows of ``registry.SELFTEST`` (3.6, D7);
a gate with neither is reported uncovered and fails the run. One case is one
temporary project, the case's files, and one real launcher call, so what is
confirmed is "the exit code, stdout and stderr, which is exactly what Claude
Code sees".
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .dispatch import Command, Refuse, Reply
from ..events import events_dir_default

_SUMMARY = "run every gate's blocking case through the launcher and confirm it blocks"

#: Seconds one launcher case may take (3.4); a slower case is reported
#: ``timeout``, never waited on forever.
CASE_TIMEOUT = 60

_BLOCK_LINE = re.compile(
    r"^vsdd-factory blocked this (?P<tool>.+) call\. "
    r"\[(?P<rule>[^/\s]+)/(?P<code>\S+) b-(?P<hex>[0-9a-f]{6})\]$"
)

#: What a ``launch_failed`` detail carries of the launcher's own stderr
#: (ORCH-160): the launcher's exit-2 line holds the remedy a person needs
#: (no Python at the floor, no uv, a broken install).  The sentence is
#: identified by the grammar ``launch.sh``'s ``fail()`` writes in gate mode
#: — ``vsdd-factory: <message> Guarded tool calls are blocked until this is
#: fixed. [<code>]`` — and the detail carries the message without the fixed
#: tail, the code in brackets kept (ORCH-842), so a longer sentence is not
#: cut into a word by the bound; what carries no such sentence is bounded,
#: so a chatty stderr cannot flood the FAIL line, and a cut line says so.
_LAUNCH_PREFIX = "vsdd-factory: "
_LAUNCH_LINE = re.compile(
    r"^vsdd-factory: (?P<msg>.+) Guarded tool calls are blocked until this is "
    r"fixed\. \[(?P<code>[A-Za-z0-9_]+)\]$"
)
_DETAIL_CARRY = 300
_DETAIL_CUT_MARK = " ..."


def _clean_carried(carried: str) -> str:
    """The carried line made printable (ORCH-843): every character that is
    not printable — the C0 and C1 controls, the escape among them, BEL, a
    carriage return, U+2028 and U+2029 — becomes one space and runs of
    spaces fold, for the detail is printed in the FAIL line a person's
    terminal renders, and a colour, a window-title or a clear-screen
    sequence must not reach it raw."""
    cleaned = "".join(ch if ch.isprintable() else " " for ch in carried)
    return re.sub(" {2,}", " ", cleaned).strip()


def _run(inv, args: argparse.Namespace) -> Reply:
    del args  # the command takes no argument
    result, code = selftest(inv.plugin_root, dict(inv.environ))
    lines = []
    for gate in result["gates"]:
        if gate["status"] == "uncovered":
            lines.append(f"{gate['id']}: NONE")
        elif gate["status"] == "blocked":
            lines.append(f"{gate['id']}: PASS")
        else:
            detail = f" ({gate['detail']})" if gate.get("detail") else ""
            lines.append(f"{gate['id']}: FAIL {gate['status']}{detail}")
    confirmed = sum(1 for gate in result["gates"] if gate["status"] == "blocked")
    lines.append(f"selftest: {confirmed} of {len(result['gates'])} gates confirmed")
    data = {
        "launcher": result["launcher"],
        "cases": result["cases"],
        "uncovered": result["uncovered"],
        "confirmed": confirmed,
        "gates": len(result["gates"]),
    }
    return Reply(ok=(code == 0), data=data, text="\n".join(lines), code=code)


def selftest(plugin_root, environ, rules=None) -> tuple[dict, int]:
    """Run every gate's cases; return ``(result, exit code)``. Never raises
    for a case fault: the fault is that case's status. The launcher itself
    missing, no ``sh`` and no usable temporary directory are faults of the
    whole call, reported by raising :class:`Refuse`."""
    launch = Path(plugin_root) / "py" / "launch.sh"
    if not launch.is_file():
        raise Refuse(f"the launcher is not readable: {launch}")
    if shutil.which("sh") is None:
        raise Refuse("no sh on the path; the launcher cannot run")
    from ..hooks import registry

    if rules is None:
        rules = registry.RULES
    result: dict = {"launcher": str(launch), "cases": [], "uncovered": [], "gates": []}
    every_case_blocked = True
    for entry in rules:
        if entry.kind != "gate":
            continue
        cases, import_error = _cases_of(entry)
        if import_error:
            result["cases"].append(
                {
                    "rule": entry.id,
                    "code": "launch_failed",
                    "status": "launch_failed",
                    "detail": import_error,
                }
            )
            result["gates"].append(
                {"id": entry.id, "status": "launch_failed", "detail": import_error}
            )
            every_case_blocked = False
            continue
        if not cases:
            result["uncovered"].append(entry.id)
            result["gates"].append({"id": entry.id, "status": "uncovered", "detail": ""})
            every_case_blocked = False
            continue
        status = "blocked"
        details = []
        for case in cases:
            case_status, detail = _run_case(launch, case, environ)
            result["cases"].append(
                {"rule": case.rule, "code": case.code, "status": case_status, "detail": detail}
            )
            # The gate's FAIL line carries each case's own detail, so a
            # not_blocked caused by the emergency switch is named in the text
            # too (WR-review), not only in the case record.
            shown = f"{case.code}: {case_status}"
            if detail:
                shown += f" ({detail})"
            details.append(shown)
            if case_status != "blocked":
                status = case_status
        if status != "blocked":
            every_case_blocked = False
        result["gates"].append(
            {"id": entry.id, "status": status, "detail": "; ".join(details)}
        )
    ok = bool(result["cases"]) and every_case_blocked and not result["uncovered"]
    return result, (0 if ok else 1)


def _cases_of(entry) -> tuple[tuple, str]:
    """The gate's cases: its module's ``SELFTEST_CASES`` when it defines them,
    else the gate's rows of ``registry.SELFTEST``. A module that cannot be
    imported, or whose ``SELFTEST_CASES`` is malformed — a case that is no
    mapping, a code that is no string, a payload JSON cannot carry, a file
    table that is no mapping of relative paths to string text — is one
    ``launch_failed`` case (3.4): ``((), error)`` — a fault of the case is
    that gate's failure, never a crash of the command (5.1)."""
    try:
        module = importlib.import_module(entry.module_name)
    except Exception as exc:  # an import fault is that gate's one case
        return (), f"{type(exc).__name__}: {exc}"
    own = getattr(module, "SELFTEST_CASES", None)
    if not own:
        from ..hooks import registry

        return tuple(case for case in registry.SELFTEST if case.rule == entry.id), ""
    cases = []
    try:
        for case in own:
            cases.append(_checked_case(entry.id, case))
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        return (), f"the module's SELFTEST_CASES is malformed: {type(exc).__name__}: {exc}"
    return tuple(cases), ""


def _checked_case(rule_id: str, case) -> object:
    """One case of the shape 3.6 declares, checked whole — the check
    ``_run_case`` would otherwise pay one fault at a time, in the middle of
    the run: ``code`` a string; ``payload`` a mapping ``json.dumps`` accepts;
    ``files`` a mapping of relative paths (no absolute path, no ``..``), each
    to string text. Anything else raises, and the caller turns the case into
    that gate's one ``launch_failed`` case."""
    from ..hooks.model import SelfCase

    if not isinstance(case, dict):
        raise TypeError(f"a case must be a mapping, got {type(case).__name__}")
    code = case.get("code", "")
    if not isinstance(code, str):
        raise TypeError(f"a case's code must be a string, got {type(code).__name__}")
    payload = case.get("payload", {})
    if not isinstance(payload, dict):
        raise TypeError(f"a case's payload must be a mapping, got {type(payload).__name__}")
    json.dumps(payload)  # a payload the launcher's JSON cannot carry raises here
    files = case.get("files", {})
    if not isinstance(files, dict):
        raise TypeError(f"a case's files must be a mapping, got {type(files).__name__}")
    for path, text in files.items():
        if not isinstance(path, str) or not path:
            raise TypeError(f"a case's file path must be a non-empty string, got {path!r}")
        if os.path.isabs(path) or ".." in path.split("/"):
            raise TypeError(f"a case's file path must be relative to the case project: {path!r}")
        if not isinstance(text, str):
            raise TypeError(f"a case's file text must be a string: {path!r}")
    return SelfCase(rule=rule_id, code=code, payload=payload, files=files)


def _with_root(value, root: str):
    """``value`` with ``{root}`` replaced by ``root`` inside every string,
    the structure walked at the value level — payloads and file texts alike —
    so a root holding a double quote or a backslash reaches the case as a
    value and ``json.dumps`` quotes it, never a splice into serialised JSON
    text (co-support-cmds-C1-3). Lists and tuples and dict keys and values
    walked, a tuple sent as a list as the serialised payload carries it;
    anything else carried through."""
    if isinstance(value, str):
        return value.replace("{root}", root)
    if isinstance(value, (list, tuple)):
        return [_with_root(item, root) for item in value]
    if isinstance(value, dict):
        return {_with_root(key, root): _with_root(item, root) for key, item in value.items()}
    return value


def _run_case(launch: Path, case, environ: dict) -> tuple[str, str]:
    """One case through the real launcher. Returns ``(status, detail)``."""
    try:
        holder = tempfile.TemporaryDirectory(prefix="vsdd-selftest-")
    except OSError as error:
        raise Refuse(f"no temporary directory for the selftest: {error}") from error
    with holder as tmp:
        root = Path(tmp)
        files = {str(path): text for path, text in case.files.items()}
        if not any(path.endswith(".factory/factory.toml") for path in files):
            files[".factory/factory.toml"] = "schema = 1\n"
        try:
            for rel, text in files.items():
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text.replace("{root}", str(root)), encoding="utf-8")
            payload = _with_root(case.payload, str(root))
        except (OSError, TypeError, ValueError) as error:
            # a fault of the prepare itself — a path the filesystem refuses
            # (a NUL byte), a value the JSON round trip cannot carry — is
            # that case's launch_failed, never a crash of the command (5.1)
            return "launch_failed", f"cannot prepare the case project: {error}"
        env = dict(environ)
        env["CLAUDE_PROJECT_DIR"] = str(root)
        env["VSDD_EVENTS_DIR"] = str(events_dir_default(root))
        env["CLAUDE_PLUGIN_ROOT"] = str(launch.resolve().parents[1])
        try:
            # The child is captured as bytes and the output decoded with
            # replacement (ORCH-844): a line that is no UTF-8 — a path in
            # another encoding a runner or uv names — is that case's
            # launch_failed, never an internal error of the command. Text
            # mode would translate a lone carriage return on the child's
            # stderr to a newline before _judge could split it at the
            # newline alone, and the launcher's sentence would be cut in
            # two (ORCH-843).
            run = subprocess.run(
                ["sh", str(launch), "hook", "gate"],
                input=json.dumps(payload).encode("utf-8"),
                capture_output=True,
                timeout=CASE_TIMEOUT,
                cwd=str(root),
                env=env,
            )
        except subprocess.TimeoutExpired:
            return "timeout", f"the case ran over {CASE_TIMEOUT} s"
        return _judge(
            case, run.returncode, run.stderr.decode("utf-8", errors="replace"), environ
        )


def _judge(case, code: int, stderr: str, environ: dict) -> tuple[str, str]:
    first = next((line for line in stderr.splitlines() if line.strip()), "")
    match = _BLOCK_LINE.match(first)
    if code == 2 and match is None:
        # The launcher said why it could not start the hook; the detail
        # carries its own line (ORCH-160): the sentence its ``fail`` writes
        # in gate mode, the LAST line of that form — a prefixed line a
        # runner wrote before it (hook.py's own floor check on the exit-13
        # path, uv's error, a traceback) must not take the remedy's place
        # (co-final-product-35-C2-2) — else the first line with the
        # product's prefix, else the first non-empty line, and the fixed
        # text stands only where stderr said nothing.  The lines are
        # cleaned before the picks, so a line made only of characters that
        # are not printable is passed over and a readable line behind it is
        # carried; the picks and the emptiness test run on the cleaned text
        # (co-final-product-67-C1-1).  Standard error is split at the
        # newline alone, so a sentence carrying a carriage return or a form
        # feed is not cut in two (ORCH-843).
        lines = [_clean_carried(line) for line in stderr.split("\n")]
        carried = None
        for line in lines:
            form = _LAUNCH_LINE.match(line)
            if form:
                carried = f"{form.group('msg')} [{form.group('code')}]"
        if carried is None:
            carried = next(
                (
                    line[len(_LAUNCH_PREFIX):]
                    for line in lines
                    if line.startswith(_LAUNCH_PREFIX)
                ),
                None,
            )
        if carried is None:
            carried = next((line for line in lines if line), None)
        detail = "exit 2 with no block line on stderr"
        if carried:
            cleaned = _clean_carried(carried)
            if len(cleaned) > _DETAIL_CARRY:
                cleaned = cleaned[:_DETAIL_CARRY] + _DETAIL_CUT_MARK
            return "launch_failed", f"{detail}: {cleaned}"
        return "launch_failed", detail
    if code == 2:
        if match.group("rule") == case.rule and match.group("code") == case.code:
            return "blocked", ""
        return (
            "wrong_block",
            f"blocked as {match.group('rule')}/{match.group('code')} instead of "
            f"{case.rule}/{case.code}",
        )
    if code == 0:
        if str(environ.get("VSDD_FACTORY_HOOKS", "") or "") == "off":
            return "not_blocked", "exit 0 with VSDD_FACTORY_HOOKS=off set"
        return "not_blocked", "exit 0"
    return "launch_failed", f"exit {code}"


COMMANDS = (
    Command(words=("hooks", "selftest"), summary=_SUMMARY, run=_run, needs="none"),
)

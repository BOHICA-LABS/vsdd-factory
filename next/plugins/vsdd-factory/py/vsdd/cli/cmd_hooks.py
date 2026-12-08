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
from ..events import events_dir_default, redact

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

#: What ``launch.sh``'s ``fail()`` writes as a code (ORCH-1520): the word in
#: the fail form's code place is given back behind a mask only where it is
#: one of the launcher's own — ``uv_unusable``, ``py_floor``, ``uv_missing``,
#: or ``launch_rc_`` and one or more ASCII digits (a whole match with
#: ``[0-9]+``, never ``\d``). Held level with the script by the reading of
#: its ``fail`` calls in tests/unit/test_fix_selftest_fail_form_shape.py.
_LAUNCH_CODE = re.compile(r"uv_unusable|py_floor|uv_missing|launch_rc_[0-9]+")
#: The pick's own carve — a message and its code in brackets — read back out
#: of the cleaned line by place, for the plain pick whose text the pick
#: already shaped: the fail form's message and code are parted before the
#: masks read them, never from a masked text (ORCH-1336).
_CARVED_LINE = re.compile(r"^(?P<msg>.+) \[(?P<code>[A-Za-z0-9_]+)\]$")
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


_MARK = "<redacted>"


def _kept_indices(base: str, masked: str) -> set:
    """The indices of ``base`` that ``masked`` carries for certain. The mark
    is the only text the masking inserts, so the piece before the first mark
    is the line's exact beginning and the piece behind the last mark its
    exact end. A piece between two marks is carried only where a pass from
    the left and a pass from the right meet at one index — its only place
    possible between the pieces already placed — so a piece that stands
    twice in overlapping runs is not placed on its earlier twin, and a piece
    one pass cannot find is carried by nobody. Each pass walks the line
    once, with ``str.find`` and ``str.rfind`` alone: the time grows with the
    line and not with its square, and no similarity match guesses a place,
    for an earliest-longest match takes a public piece's twin inside a
    dropped value for the piece
    (co-final-product-99-r2-C1-1, co-final-product-99-r2-C2-1)."""
    if masked == base:
        return set(range(len(base)))
    pieces = masked.split(_MARK)
    if len(pieces) == 1:
        return set()
    first, last = pieces[0], pieces[-1]
    if not base.startswith(first):
        return set()
    kept = set(range(len(first)))
    low, high = len(first), len(base) - len(last)
    if high < low or not base.endswith(last):
        high = len(base)
    else:
        kept.update(range(high, len(base)))
    middle = [piece for piece in pieces[1:-1] if piece]
    left = {}
    position = low
    for index, piece in enumerate(middle):
        at = base.find(piece, position, high)
        if at < 0:
            continue
        left[index] = at
        position = at + len(piece)
    right = {}
    end = high
    for index in range(len(middle) - 1, -1, -1):
        at = base.rfind(middle[index], low, end)
        if at < 0:
            continue
        right[index] = at
        end = at
    for index, at in left.items():
        if right.get(index) == at:
            kept.update(range(at, at + len(middle[index])))
    return kept


def _carry_kept(carried, kept: set) -> str:
    """The carried ``(index, character)`` pairs joined: a character whose
    index is kept — or that the pick's shape inserted (index ``None``) —
    stands, and every run of characters no order keeps becomes one
    ``<redacted>``, a run that ends the line included
    (co-final-product-99-r2-C2-2)."""
    out = []
    run = False
    for index, ch in carried:
        if index is None or index in kept:
            if run:
                out.append(_MARK)
                run = False
            out.append(ch)
        else:
            run = True
    if run:
        out.append(_MARK)
    return "".join(out)


def _bound_detail(cleaned: str, cut: bool) -> str:
    """The bound and its cut mark (ORCH-842): where the marks make the
    carried text longer than the bound, it is cut at the bound, and every
    line the window cut says so."""
    if len(cleaned) > _DETAIL_CARRY:
        cleaned, cut = cleaned[:_DETAIL_CARRY], True
    if cut:
        cleaned += _DETAIL_CUT_MARK
    return cleaned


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
        # feed is not cut in two (ORCH-843).  The carried line is masked
        # (ORCH-930) — the fallback takes whatever a runner or uv wrote
        # first, and a credential named there does not ride the FAIL line
        # or the JSON.  The first mask reads the line as it came, the line
        # it handed on is cleaned, and the union of the two orders, carried
        # over the cleaned line, is bounded by what stood in the first
        # characters of the base itself (ORCH-986,
        # co-final-product-99-r2-C1-1).
        raws = stderr.split("\n")
        lines = [_clean_carried(line) for line in raws]
        carried = None
        # The pick keeps the line as it came beside the cleaned one (ORCH-986):
        # the masking below reads the line before the cleaning, and the pick's
        # own shape is given back to the masked result by ``how`` and
        # ``came_whole`` — the prefix and the fail tail are taken off once,
        # where the pick took them off the line as it came
        # (co-final-product-99-r2-C1-4); else the pick's raw text is the
        # whole line, and the fail form's shape is parted by place on the
        # cleaned line before the masks (ORCH-1336) — the prefixed pick's
        # strip is the one shape still read on a masked text.
        came_as, how, came_whole = None, None, False
        for raw, line in zip(raws, lines):
            form = _LAUNCH_LINE.match(line)
            if form:
                carried = f"{form.group('msg')} [{form.group('code')}]"
                raw_form = _LAUNCH_LINE.match(raw)
                came_whole, how = raw_form is None, "fail-form"
                came_as = (
                    f"{raw_form.group('msg')} [{raw_form.group('code')}]"
                    if raw_form
                    else raw
                )
        if carried is None:
            for raw, line in zip(raws, lines):
                if line.startswith(_LAUNCH_PREFIX):
                    carried = line[len(_LAUNCH_PREFIX):]
                    came_whole, how = not raw.startswith(_LAUNCH_PREFIX), "prefixed"
                    came_as = (
                        raw[len(_LAUNCH_PREFIX):]
                        if raw.startswith(_LAUNCH_PREFIX)
                        else raw
                    )
                    break
        if carried is None:
            for raw, line in zip(raws, lines):
                if line:
                    carried, came_as, how = line, raw, "fallback"
                    break
        detail = "exit 2 with no block line on stderr"
        if carried:
            # Two masking orders are carried together over the cleaned line
            # (ORCH-986, co-final-product-99-r2-C1-1): the line masked as it
            # came and cleaned, and the cleaned line masked — the cleaning
            # turns a colour's escape or a zero-width character into a
            # space, and the space stands between a name's ``=`` and its
            # value or cuts a value in two, so either pass alone lets a
            # value ride.  The masks read the whole carried line, not a
            # window of it: a value the window split rode the detail
            # (co-final-product-99-C2-1), and the redactor's own cost on a
            # long run of a secret-name word (co-final-product-99-C1-3)
            # rides the redactor's round.  Neither order reads the other's
            # output, so no pass re-masks a mark
            # (co-final-product-99-r2-C1-4).
            base = _clean_carried(came_as)
            order_a = redact(base)
            order_b = _clean_carried(redact(came_as))
            # What the base carries of the cleaned line, by place: the
            # pick's own shape put on the base — the fail form's message
            # and code, the prefixed line without its prefix — so the
            # detail ends where its plain twin's ends.  The detail carries
            # only what stood in the first ``_DETAIL_CARRY`` characters of
            # that shape (the third pass's ruling on ORCH-1102): nothing
            # that stood behind the bound the base read moves up because a
            # masked value shortened the text, and the unit shows nothing
            # on any line its base did not show, whatever the redactor
            # knows.  A value that straddles the bound is still masked
            # whole — the masks read the whole line — and its mark stands.
            shape = list(enumerate(base))
            # The fail form's shape is read before the masks and never from
            # a masked text (ORCH-1336): the message and the code are parted
            # by place on the cleaned line — for a wrapped pick out of the
            # cleaned line's own grammar, for the plain pick out of the tail
            # the pick took off — so the masking below reads the message
            # alone, and the code is the form's own word, masked apart and
            # put back in its brackets behind the masked message.  No branch
            # matches the fail form again on a masked text.
            parted = None
            if came_whole and how == "fail-form":
                form = _LAUNCH_LINE.match(base)
                if form:
                    # The bracket pair is inserted; the message's and the
                    # code's places are the base's own, so ``len(shape)`` is
                    # the length of what the base carries — the bound of 300
                    # counts it as the plain twin's shape does, for the
                    # shortcut above and for the cut below (ORCH-1102).
                    parted = (
                        *form.span("msg"),
                        *form.span("code"),
                        form.group("code"),
                        None,
                    )
            elif came_whole and how == "prefixed" and base.startswith(_LAUNCH_PREFIX):
                shape = shape[len(_LAUNCH_PREFIX):]
            elif how == "fail-form":
                # the plain pick carved the message and the code out of the
                # line as it came: the cleaned base ends in the tail the
                # pick took off, and the message is what stands before it
                carved = _CARVED_LINE.match(base)
                if carved:
                    tail_len = len(carved.group("code")) + 3
                    parted = (
                        0,
                        carved.span("msg")[1],
                        *carved.span("code"),
                        carved.group("code"),
                        came_as[: len(came_as) - tail_len],
                    )
            if parted is not None:
                (
                    msg_start,
                    msg_end,
                    code_start,
                    code_end,
                    code,
                    came_msg,
                ) = parted
                shaped_raw = came_msg is not None
                msg_a = redact(base[msg_start:msg_end])
                if shaped_raw:
                    msg_b = _clean_carried(redact(came_msg))
                else:
                    msg_b = _clean_carried(redact(base[msg_start:msg_end]))
                # The tail carries the code as the line holds it, unmasked:
                # measured on the round's own-forms corpus on the top and on
                # the lay (297 and 263 lines that give a bracketed word
                # back), no line gives a word whose own mask is another
                # text — the word in the code's place is the base's own,
                # kept by the joined masks or one of the launcher's own
                # codes the constant names, and every one of the four reads
                # the tree's redact unchanged.
                tail = " [" + code + "]"
                # The joined read still judges the code in the corner where
                # the message's last word takes it for a value (a flag that
                # asks a value, a header's name and colon with nothing
                # behind it): the code is given back where the joined masks
                # kept the tail's places whole, and where the message's own
                # mask ran to the message's end and the joined order is that
                # same masked message behind the head — the one mark that
                # hides the code is then the message's last value running
                # to the line's end, the header's value of ORCH-985.  Where
                # the code took a mark of its own, the tree's joined answer
                # stands.  A code the mask reads alone stays masked whoever
                # reads it.
                kept_joined = _kept_indices(base, order_a) & _kept_indices(
                    base, order_b
                )
                # The code is given back behind a mask that ran to its end
                # only where it is one of the launcher's own (ORCH-1520): a
                # word of the code's place that launch.sh's ``fail()`` does
                # not write stays behind the mask, and the tree's joined
                # answer stands. Where the joined masks kept the tail's
                # places the code's places are the base's own, and no word
                # of it is asked of the constant.
                gives = (
                    kept_joined.issuperset(range(msg_end, len(base)))
                    or (
                        _LAUNCH_CODE.fullmatch(code)
                        and msg_a.endswith(_MARK)
                        and order_a == base[:msg_start] + msg_a
                    )
                    or (
                        _LAUNCH_CODE.fullmatch(code)
                        and msg_b.endswith(_MARK)
                        and order_b == _clean_carried(base[:msg_start] + msg_b)
                    )
                )
                # Where the joined masks hid the tail and the pick shaped the
                # raw line (the plain fail form, ORCH-1336), the base's own
                # computation answers: the shape by place is the base's own,
                # the bracket pair among them as the line holds them, and the
                # detail is the tree's joined answer — the one masked text
                # where the two orders agree and the shape is within the
                # bound, else the places both orders keep, with the cut mark
                # where the shape runs past the bound. No inserted character
                # stands where the joined masks hid the tail. The wrapped
                # pick is not moved.
                if not gives and shaped_raw:
                    shape = [(i, base[i]) for i in range(len(base))]
                    if len(shape) <= _DETAIL_CARRY and order_a == order_b:
                        cleaned = order_a
                        return (
                            "launch_failed",
                            f"{detail}: {_bound_detail(cleaned, False)}",
                        )
                    cleaned = _carry_kept(shape[:_DETAIL_CARRY], kept_joined)
                    return (
                        "launch_failed",
                        f"{detail}: {_bound_detail(cleaned, len(shape) > _DETAIL_CARRY)}",
                    )
                # the shape by place: the message's own places in the base,
                # the bracket pair inserted, and the code's own places in the
                # base — the count the base carried, so the bound of 300
                # counts what it counted
                shape = (
                    [(i, base[i]) for i in range(msg_start, msg_end)]
                    + [(None, " "), (None, "[")]
                    + [(i, base[i]) for i in range(code_start, code_end)]
                    + [(None, "]")]
                )
                # The message's places are kept by the message's two reads;
                # the code's places by the code's own mask where the joined
                # read gave the tail back, else by the joined masks.
                kept = {
                    msg_start + place
                    for place in _kept_indices(base[msg_start:msg_end], msg_a)
                } & {
                    place
                    for place in _kept_indices(base, order_b)
                    if msg_start <= place < msg_end
                }
                if gives:
                    kept |= {
                        code_start + place
                        for place in _kept_indices(code, redact(code))
                    }
                else:
                    kept |= {
                        place
                        for place in kept_joined
                        if code_start <= place < code_end
                    }
                # One text, placed by nobody: the plain pick where the
                # message's two reads agree, and the wrapped pick where the
                # two orders and the message's reads agree besides — the
                # detail is the message's masked text and the masked code in
                # its brackets where the tail is given back, else the tree's
                # own joined answer.  Placement is for the orders'
                # disagreement alone.
                if (
                    msg_a == msg_b
                    and len(shape) <= _DETAIL_CARRY
                    and (shaped_raw or order_a == order_b)
                ):
                    cleaned = msg_a + tail if gives else order_a
                    return "launch_failed", f"{detail}: {_bound_detail(cleaned, False)}"
                # Where the orders differ (or the line runs past the bound),
                # the placed carry answers: a character of the shape stands
                # where the reads keep it, a run either drops is one mark.
                cleaned = _carry_kept(shape[:_DETAIL_CARRY], kept)
                return (
                    "launch_failed",
                    f"{detail}: {_bound_detail(cleaned, len(shape) > _DETAIL_CARRY)}",
                )
            if order_a == order_b and len(shape) <= _DETAIL_CARRY:
                # The two orders one masked text, and nothing of the line
                # behind the bound: that text is the detail's line and
                # nothing is placed — the first mark's detail, character
                # for character.
                cleaned = order_a
                if came_whole and how == "prefixed" and cleaned.startswith(_LAUNCH_PREFIX):
                    cleaned = cleaned[len(_LAUNCH_PREFIX):]
                return "launch_failed", f"{detail}: {_bound_detail(cleaned, False)}"
            # Where the orders differ (or the line runs past the bound),
            # each order's carried characters are known for certain or not
            # carried: a character of the cleaned line stands where both
            # orders keep it, a run either drops is one mark, and every
            # piece is placed exactly or not at all — no guess of place.
            kept = _kept_indices(base, order_a) & _kept_indices(base, order_b)
            cleaned = _carry_kept(shape[:_DETAIL_CARRY], kept)
            return (
                "launch_failed",
                f"{detail}: {_bound_detail(cleaned, len(shape) > _DETAIL_CARRY)}",
            )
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

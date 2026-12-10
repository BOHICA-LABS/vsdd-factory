"""The flag checks of choosing and planning (package F5;
tables/flag-checks.toml): F-CHOICE as the part ``flags`` of ``vsdd gate
spec``, and F-RECORD's plan part, F-REQUIRE and F-READY as rows of
``vsdd gate plan``, whole plan and ``--story``.

The one refusal shape: a finding built by ``gate-plan``'s builder with the
key ``<check>:<code>:<subject>``, the owner the table gives and the file as
``location.path``. What a check cannot measure is never a pass: it is the
``unmeasured`` list of :func:`_metrics` and, while it lasts, no counts
(:data:`Outcome`'s table). Only a ``ConfigError`` of the project's
configuration leaves this module — every other fault a caller or input
causes becomes ``unmeasured``.
"""

from __future__ import annotations

import json
import re
import stat
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import settings as ST

__all__ = [
    "CHOICE_REQUIRED",
    "HEADINGS",
    "Outcome",
    "choice",
    "departures",
    "evidence_form",
    "plan",
    "remove_when",
    "required_empty",
]

#: The eleven keys F-CHOICE refuses missing or empty while ``enabled`` is
#: true (the refuses cell's "With ``enabled = true``" list, in order).
CHOICE_REQUIRED: tuple[str, ...] = (
    "source",
    "decision",
    "standard",
    "interface",
    "read_patterns",
    "bypass_patterns",
    "test_patterns",
    "definitions",
    "runbook",
    "override_env",
    "kill_switch_seconds",
)

#: The four contract names the proposal's ``contracts`` table names
#: (topics/flag-system-choice.md, "The product-owner writes the four
#: contracts"); a missing one is refused (finding WR-flags-plan-8).
CONTRACT_NAMES: tuple[str, ...] = ("fallback", "startup", "kill_switch", "offline")

_CONTRACT_NAMES = CONTRACT_NAMES

#: The decision record's headings (topics/flag-system-choice.md, "What the
#: record must answer") and when each is required: ``always``; ``detected``
#: with ``detected = true``; ``standard`` with ``standard`` ``partial`` or
#: ``none``; ``home-built`` with ``source = "home-built"``.
HEADINGS: tuple[tuple[str, str], ...] = (
    ("Source of the choice", "always"),
    ("Existing flag reads", "detected"),
    ("Interface", "always"),
    ("Where flags are evaluated", "always"),
    ("Defaults and failure", "always"),
    ("Tests and local runs", "always"),
    ("Kill switch", "always"),
    ("Definitions and keys", "always"),
    ("Why the interface is not OpenFeature", "standard"),
    ("Why no established system fits", "home-built"),
)

#: Entries past this stand in ``more``; a text is cut at 200 characters
#: (section 3.1).
LIST_MAX = 40

_CUT = 200

_OWNER = "architect"
_PRODUCT_OWNER = "product-owner"
_STORY_WRITER = "story-writer"


def _faults() -> tuple:
    """The six input faults one handler catches (plan 5.1): everything else
    rises to the guarded wrapper. :class:`~vsdd.config.ConfigError` of the
    project's own configuration is none of them — it leaves
    :func:`choice` and :func:`plan`."""
    from ..state.artifacts import ArtifactError
    from ..state.gitrun import GitError
    from ..state.store import StoreError

    return (GitError, StoreError, ArtifactError, OSError, ValueError)


def _hub(config) -> bool:
    """Whether the project's layout is a hub: ``project.layout = "hub"``
    (finding FP-6; the layout itself is hub-state's to build)."""
    data = getattr(config, "data", config)
    if not isinstance(data, dict):
        return False
    project = data.get("project")
    if not isinstance(project, dict):
        return False
    return str(project.get("layout", "single")) == "hub"


def _hub_guard(config) -> str:
    """The hub guard's sentence (FP-6, the widening's hub-gates 3.2): a
    call of the checks at the hub level alone is never a quiet pass — at a
    hub they run once a member, and the members are named for the remedy."""
    from ..hub import names

    members = ", ".join(names(config)) or "(no members)"
    return f"at a hub the flag checks run once a member: name one of {members}"


#: Public names for the one home of each helper (finding WR-flags-plan-21):
#: the fill and the gates read these, never this module's underscores.


def _rows_as_findings(rows: list) -> list[dict]:
    """Tagged unmeasured lines as findings, each under its own check and
    located at the file the line names (finding WR-flags-plan-C1-3). A row
    is ``(check, subject, rel, line)``."""
    out: list[dict] = []
    for check, subject, rel, line in rows:
        out.append(_finding(check, "unmeasured", subject or "unmeasured",
                            str(line), _OWNER, rel=rel or ".factory/factory.toml"))
    return out


def _say(bucket: list, check: str, line: str, subject: str = "", rel: str = "") -> None:
    """One unmeasured line, tagged with the check that could not measure it,
    the subject its finding carries and the file the line names (finding
    WR-flags-plan-C1-3)."""
    if not subject:
        subject = str(line).split(":", 1)[0].strip()[:80] or "unmeasured"
    bucket.append((check, subject, rel, line))


@dataclass(frozen=True)
class Outcome:
    """One check's answer: the findings of the clauses that failed and the
    nine ``metrics.flags`` keys (section 3.1)."""

    findings: tuple
    metrics: dict


# ----------------------------------------------------------------- metrics ---


def _metrics(state: str, ran: list[str], *, head: str = "", counts=None,
             would_require=None, exempt=None, permanent=None,
             unmeasured=None) -> dict:
    """The nine keys, built on every path: ``state``, ``ran``, ``head``,
    ``counts``, ``would_require``, ``exempt``, ``permanent``,
    ``unmeasured``, ``more``."""
    capped: dict = {
        "would_require": list(would_require or ()),
        "exempt": list(exempt or ()),
        "permanent": list(permanent or ()),
        "unmeasured": list(unmeasured or ()),
    }
    more: dict[str, int] = {}
    for name, rows in list(capped.items()):
        if len(rows) > LIST_MAX:
            more[name] = len(rows) - LIST_MAX
            capped[name] = rows[:LIST_MAX]
    return {
        "state": state,
        "ran": list(ran),
        "head": head,
        "counts": counts,
        "would_require": capped["would_require"],
        "exempt": capped["exempt"],
        "permanent": capped["permanent"],
        "unmeasured": [_cut_text(one) for one in capped["unmeasured"]],
        "more": more,
    }


def _cut_text(text: str) -> str:
    return str(text)[:_CUT]


def evidence_form(metrics: dict) -> dict:
    """What the evidence record holds (RESOLUTIONS-state P7): counts and ids
    only — ``state``, ``ran``, ``head`` and ``counts`` as they are; of
    ``would_require``, ``exempt`` and ``permanent`` the first
    :data:`LIST_MAX` ids, each beside ``<name>_n``, its total; of
    ``unmeasured`` the first 8 lines each cut at 100 characters, beside
    ``unmeasured_n``; no ``more``."""
    from . import story_checks as SCK

    out: dict = {}
    out["state"] = metrics.get("state")
    out["ran"] = list(metrics.get("ran") or ())
    out["head"] = metrics.get("head", "")
    out["counts"] = metrics.get("counts")
    more = metrics.get("more") or {}
    for name in ("would_require", "exempt", "permanent"):
        rows = list(metrics.get(name) or ())
        ids = []
        for row in rows[: SCK.LIST_MAX]:
            ids.append(row if isinstance(row, str) else str(
                (row or {}).get("story") or (row or {}).get("key") or ""))
        out[name] = ids
        out[f"{name}_n"] = len(rows) + int(more.get(name, 0))
    unmeasured = [str(one)[: SCK.NAME_MAX] for one in list(metrics.get("unmeasured") or ())[:8]]
    out["unmeasured"] = unmeasured
    # the total, the entries past LIST_MAX included (P7; finding
    # WR-flags-plan-20)
    out["unmeasured_n"] = (len(list(metrics.get("unmeasured") or ()))
                           + int(more.get("unmeasured", 0)))
    return out


def _finding(check: str, code: str, subject: str, message: str, owner: str,
             rel: str = "") -> dict:
    """One finding by gate-plan's builder: the key
    ``<check>:<code>:<subject>``, the owner, the file as the path."""
    from ..gates.planlib import finding as pl_finding

    return pl_finding(rel or ".factory/factory.toml", f"{check}:{code}", message,
                      owner, subject=subject)


# ------------------------------------------------------------------ shared ---


def _flags_state(config) -> tuple[str, dict]:
    """The project's flags state and ``cfg.data["flags"]`` from a loaded
    configuration or mapping."""
    data = getattr(config, "data", config)
    if not isinstance(data, dict):
        return "off", {}
    flags = data.get("flags")
    if not isinstance(flags, dict):
        return "off", {}
    return ST.state(flags), flags


def integration_head(project, config, repo: str = "") -> str:
    """The local branch ``[branches].integration``, never fetched (plan
    D5, fact 3): its commit id, ``""`` for an absent or unborn branch. A
    git fault that is not the branch's absence raises
    :class:`~vsdd.state.gitrun.GitError`: the caller makes it
    ``unmeasured`` (finding WR-flags-plan-3). At a
    member the git is the member's own (the widening's hub-gates, 3.2: the
    flag checks of the plan read over ``site.git``). A name git
    ``check-ref-format`` refuses can be no branch (ORCH-1061, ruling
    (Y2) way (a)): the name is asked first, and where a file stands at
    its path under the git directory it is answered as any ref that is
    there and reads no commit id, while where nothing stands the branch
    is absent — a configured integration branch is a branch's name, and
    never a revision read for another tree."""
    root = Path(project)
    if repo:
        from ..state import hub as SH

        root = SH.site(root, repo).git
    data = getattr(config, "data", config)
    branches = data.get("branches", {}) if isinstance(data, dict) else {}
    integration = "develop"
    if isinstance(branches, dict):
        integration = str(branches.get("integration", "develop") or "develop")
    ref = f"refs/heads/{integration}"
    from ..state.gitrun import GitError, git

    try:
        git(root, "check-ref-format", ref)
    except GitError as format:
        if format.returncode != 1:
            raise
        # no ref of that name can stand (measured on git 2.43.0 and on
        # the floor 2.34.1: exit 1 for every name that is no branch):
        # where a file stands at its path under the git directory the
        # name is a ref that is there and reads no commit id, and where
        # nothing stands the branch is absent (ORCH-1061, ruling (Y2)
        # way (a))
        if _ref_stands(root, ref):
            raise GitError(f"{ref} is there and reads no commit id",
                           1, "") from format
        return ""
    return _head_of(root, ref)


def _head_of(root: Path, ref: str) -> str:
    """The commit id ``ref`` names, asked of git, never judged from the
    ref file's bytes (co-final-product-85-C2-2, over ORCH-710). The
    peeled verify answers the standing head. Past its exit 1, the
    unpeeled verify names a ref that holds an object no commit peels
    from, and ``git symbolic-ref --quiet`` is asked what the ref is:
    exit 1 is answered by :func:`_ref_stands` — a ref that stands read
    no commit id, and nothing stands and the branch is absent — and
    exit 0 hands the target it printed over: ``symbolic-ref`` resolves
    a chain of symbolic refs itself and prints the chain's end (a
    chain of three prints its end, a self-running chain and a chain
    deeper than git follows exit 128 "No such ref": measured on git
    2.43.0 and on the floor 2.34.1), so the printed end is judged once.
    A target that begins with ``refs/`` is judged by the same steps; any
    other target is never handed to a verify, whose search of tags,
    branches and remote branches would answer another ref's commit
    (ORCH-1060) — it is read where git reads it, at the top of the git
    directory, and answers the unmeasured line when something stands
    there and the absent branch when nothing does. Any other exit of
    the two git questions (a broken ref file, a symbolic chain deeper
    than git follows, a ref in a folder the reader cannot search) is
    the unmeasured line."""
    from ..state.gitrun import GitError, git

    try:
        out = git(root, "rev-parse", "--verify", "--quiet",
                  f"{ref}^{{commit}}", check=True)
    except GitError as exc:
        if exc.returncode != 1:
            raise
        # exit 1 is the branch's absence and a ref that is there and reads
        # no commit id alike (ORCH-710): the unpeeled verify and the
        # symbolic-ref question tell the two apart. The unpeeled verify
        # exits 0 exactly when the ref names an object that is no commit —
        # a tree's id, or an id whose object is gone, loose or packed.
        try:
            git(root, "rev-parse", "--verify", "--quiet", ref, check=True)
        except GitError as unpeeled:
            if unpeeled.returncode != 1:
                raise
        else:
            raise GitError(f"{ref} is there and reads no commit id", 1,
                           "") from exc
        try:
            target = git(root, "symbolic-ref", "--quiet", ref, check=True)
        except GitError as symbolic:
            if symbolic.returncode == 1:
                # not a symbolic ref: a ref of the name may still stand
                if _ref_stands(root, ref):
                    raise GitError(f"{ref} is there and reads no commit id",
                                   1, "") from exc
                return ""  # an absent or unborn branch (fact 3)
            # any other exit: git reads no ref where one may stand — a
            # broken loose ref or packed line, a symbolic chain deeper
            # than git follows, a ref the reader may not reach — never
            # the branch's absence
            raise GitError(f"{ref} is there and reads no commit id",
                           1, "") from symbolic
        target = target.strip()
        if target.startswith("refs/"):
            # a full ref name is judged by the same steps: git resolved
            # the chain and printed its end
            return _head_of(root, target)
        # a target that is no full ref name is read where git reads it,
        # at the top of the git directory — never searched for
        # (ORCH-1060, ruling (Y1))
        if _ref_stands(root, target):
            raise GitError(f"{target} is there and reads no commit id",
                           1, "") from exc
        return ""  # nothing stands at the target: the absent branch
    return out or ""


def _ref_stands(root: Path, ref: str) -> bool:
    """Whether a ref of the name stands at all, read for the one question
    (co-final-product-85-C2-2): git's own listing answers it by no exit
    code — a broken loose ref is ``for-each-ref``'s successful no-op with
    a warning on standard error, a packed line that names the ref with no
    id is a silent success — so the loose file and packed-refs are read
    here, after ``git symbolic-ref --quiet`` has answered "not symbolic"
    (exit 1). The ref stands when its loose file is a regular file or
    cannot be stat'ed (an OSError short of the ref's absence: a folder
    the reader cannot search is answered before this reader, by git's
    exit 128 "No such ref" — measured on 2.43.0), or when packed-refs
    names it. A missing file and a name under a plain file (ENOTDIR) are
    the branch's absence, as git reads them."""
    from ..state.gitrun import git

    where = git(root, "rev-parse", "--git-path", ref, check=True).strip()
    path = Path(where)
    if not path.is_absolute():
        path = root / path
    try:
        mode = path.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        # no loose file: packed-refs is still to be read. ENOTDIR is an
        # absence too, git's own reading (a name under a plain file —
        # measured: both verifies and `symbolic-ref --quiet` exit 1, and
        # git's files backend answers the ref as missing)
        pass
    except OSError:
        return True
    else:
        if stat.S_ISREG(mode):
            return True
    packed = Path(git(root, "rev-parse", "--git-path", "packed-refs",
                      check=True).strip())
    if not packed.is_absolute():
        packed = root / packed
    try:
        lines = packed.read_text(encoding="utf-8",
                                 errors="replace").splitlines()
    except OSError:
        return False
    return any(not line.startswith(("#", "^")) and
               (line == ref or line.endswith(f" {ref}"))
               for line in lines)


def required_empty(config, keys) -> list[str]:
    """The keys of ``keys`` whose value in ``config``'s flags is missing or
    empty, in the order given (plan 3.1). ``0`` is a value
    (``kill_switch_seconds = 0``)."""
    data = getattr(config, "data", config)
    flags = data.get("flags", {}) if isinstance(data, dict) else {}
    values = flags.get("values", {}) if isinstance(flags, dict) else {}
    out: list[str] = []
    for key in keys:
        value = values.get(key)
        if value is None or value == "":
            out.append(key)
        elif isinstance(value, (list, tuple, dict)) and not value:
            out.append(key)
    return out


def remove_when(text: str) -> tuple[str, str]:
    """One removal condition by plan D7, as the two fields:
    ``("date", "<yyyy-mm-dd>")`` or ``("after", "<story or epic id>")``.
    Any other text raises :class:`~vsdd.state.artifacts.ArtifactError`.
    Whether the id names a story or an epic, a live one, is the caller's
    question."""
    from ..state.artifacts import ArtifactError

    if not isinstance(text, str):
        raise ArtifactError(f"remove_when {text!r} is no text")
    if text.startswith("date:"):
        day = text[len("date:"):]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            raise ArtifactError(
                f"remove_when {text!r}: the day is no yyyy-mm-dd"
            )
        try:
            date.fromisoformat(day)
        except ValueError as exc:
            raise ArtifactError(f"remove_when {text!r}: no such day ({exc})") from None
        return ("date", day)
    if text.startswith("after:"):
        ident = text[len("after:"):]
        if not ident or not _id_of_kind(ident, "story") and not _id_of_kind(ident, "epic"):
            raise ArtifactError(
                f"remove_when {text!r}: the id names no story or epic of the registry"
            )
        return ("after", ident)
    raise ArtifactError(
        f"remove_when {text!r}: neither date:<yyyy-mm-dd> nor after:<story or epic id>"
    )


def _id_of_kind(ident: str, kind: str) -> bool:
    from ..state.artifacts import registry

    row = registry().kinds.get(kind)
    if row is None or row.id_re is None:
        return bool(ident)
    return row.id_re.fullmatch(ident) is not None


def _tc_table(root: Path) -> tuple[dict | None, str, str]:
    """The ``[flags]`` table of the toolchain file, its path, and why the
    table is ``None``: ``""`` when the file is read (with or without the
    table), ``absent`` when no file is there, else the parse error (5.1
    row 1: a file that is not TOML is unmeasured, naming the file)."""
    from ..state.toolchain import TOOLCHAIN_REL

    rel = str(TOOLCHAIN_REL)
    path = root / TOOLCHAIN_REL
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None, rel, "absent"
    try:
        parsed = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return None, rel, f"the toolchain file is not TOML: {exc}"
    table = parsed.get("flags")
    return (table if isinstance(table, dict) else None), rel, ""


def _load(root: Path):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


#: Public names for the one home of each helper (finding WR-flags-plan-21):
#: the fill and the gates read these, never this module's underscores.
flags_state = _flags_state
build_metrics = _metrics
load_config = _load
tc_table = _tc_table
hub_layout = _hub


def _member_config(root: Path, repo: str):
    """The member's view of the configuration at ``repo``, ``None`` without
    one or at a project that is no hub (the widening's hub-gates)."""
    if not repo:
        return None
    from ..hub import is_hub
    from ..hub import view as vh_view

    config = _load(root)
    if config is None or not is_hub(config):
        return None
    return vh_view(config, repo)


def _git_at(root: Path, repo: str) -> Path:
    """The directory the git of one flags read runs at: the member's own at
    a member (F2: a member's commit is an invalid reference in the hub's)."""
    if not repo:
        return root
    from ..state import hub as SH

    return SH.site(root, repo).git


def _head_class_files(root: Path, head: str, config, class_name: str,
                      repo: str = "") -> list[str]:
    """The head's files of one path class, judged at themselves (plan D3):
    the class is :func:`path_class` under the paths in force. At a member
    the files are the member's, read in its own repository."""
    from ..project import path_class

    data = getattr(config, "data", config)
    from .scanner import files_at

    git_at = root
    if repo:
        from ..state import hub as SH

        git_at = SH.site(root, repo).git
    return [
        name for name in files_at(git_at, head)
        if path_class(root / name, root=root, config=data) == class_name
    ]


def _glob_problem(glob: str, class_files: list[str], source_files: set[str],
                  root: Path, config, class_name: str) -> str | None:
    """D3: a glob is in a class when it is relative with no ``..`` segment
    and no ``\\``; its sample has that class; and so has every file of the
    head it matches — ``class_files`` is every head file, so a matched file
    of another class is refused (finding WR-flags-plan-8)."""
    from ..globs import glob_regex

    if glob.startswith("/") or "\\" in glob or ".." in Path(glob).parts:
        return f"the glob {glob!r} is not relative to the project"
    try:
        pattern = glob_regex(glob)
    except _faults() as exc:
        return f"the glob {glob!r} cannot be read ({exc})"
    sample = re.sub(r"\*\*|\*|\?", "x", glob)
    from ..project import path_class

    data = getattr(config, "data", config)
    got = path_class(root / sample, root=root, config=data)
    if got != class_name:
        return (
            f"the glob {glob!r} samples into the path class {got or 'none'}, "
            f"not {class_name}"
        )
    for name in class_files:
        if pattern.fullmatch(name) and name not in source_files:
            return (
                f"the glob {glob!r} matches {name}, which is no file of the "
                "class source"
            )
    return None


# ----------------------------------------------------------------- F-CHOICE ---


def choice(project, repo: str = "") -> Outcome:
    """F-CHOICE (tables/flag-checks.toml): the ``[flags]`` table of the
    toolchain file judged, and, ``enabled = true``, the head scanned. At a
    member, ``repo`` gives the member's view and git (the widening's
    hub-gates)."""
    root = Path(project)
    from ..config import ConfigError

    try:
        config = _member_config(root, repo) or _load(root)
    except ConfigError:
        raise  # 3.1: the project configuration's own error leaves
    except _faults() as exc:
        # ran carries F-CHOICE on every path that yields a finding or an
        # unmeasured line (finding WR-flags-plan-C1-2)
        un_rows: list[tuple[str, str, str, str]] = []
        _say(un_rows, "F-CHOICE", f"the configuration cannot be read: {exc}",
             subject="the configuration")
        return Outcome(tuple(_rows_as_findings(un_rows)),
                       _metrics("off", ["F-CHOICE"], unmeasured=_lines(un_rows)))
    state, _flags = _flags_state(config)
    table, tc_rel, problem = _tc_table(root)
    from ..state.cycles import STANDING, closure_read

    ingested = closure_read(root, STANDING, "ingest") is not None
    findings: list[dict] = []
    un_rows: list[tuple[str, str, str, str]] = []
    if _hub(config):
        # FP-6: a hub layout is hub-state's to build; never a quiet pass
        _say(un_rows, "F-CHOICE", _hub_guard(config),
             subject="hub layout")
        return Outcome(tuple(_rows_as_findings(un_rows)),
                       _metrics(state, ["F-CHOICE"], unmeasured=_lines(un_rows)))
    if table is None:
        if ingested:
            # D2: after an ingest the table needs [flags] with detected,
            # whether the file is absent or holds no table
            findings.append(_finding(
                "F-CHOICE", "no_detected", tc_rel,
                "this project was ingested: the toolchain file needs "
                "[flags] with detected = true or false",
                _OWNER, rel=tc_rel))
            return Outcome(tuple(findings),
                           _metrics(state, ["F-CHOICE"], unmeasured=[]))
        if problem and problem != "absent":
            # 5.1 row 1: a file that is there and does not read as TOML is
            # unmeasured, naming the file, located at that file (finding
            # WR-flags-plan-C1-3); a file that is not there at all is the
            # nothing-to-check of a project with no proposal
            _say(un_rows, "F-CHOICE", f"{tc_rel}: {problem}", subject=tc_rel,
                 rel=tc_rel)
            return Outcome(tuple(_rows_as_findings(un_rows)),
                           _metrics(state, ["F-CHOICE"], unmeasured=_lines(un_rows)))
        return Outcome((), _metrics(state, []))
    return _judge_choice(root, config, state, table, tc_rel, ingested, repo=repo)


def _lines(rows: list) -> list[str]:
    """The plain lines of tagged unmeasured rows: what ``metrics`` holds."""
    return [str(row[3]) for row in rows]


def _judge_choice(root, config, state, table, tc_rel, ingested,
                  repo: str = "") -> Outcome:
    findings: list[dict] = []
    unmeasured: list[str] = []
    ran = ["F-CHOICE"]
    head = ""
    try:
        cleaned = ST.check(table, "approved", "[flags] of the toolchain file")
    except _faults() as exc:  # D1: the one invalid finding
        return Outcome(
            (
                _finding("F-CHOICE", "invalid", tc_rel,
                         f"the [flags] table does not parse as a proposal: {exc}",
                         _OWNER, rel=tc_rel),
            ),
            _metrics(state, ran, unmeasured=[]),
        )
    detected = cleaned.get("detected") is True
    enabled = cleaned.get("enabled")
    declined = str(cleaned.get("declined", "") or "")
    if ingested and "detected" not in cleaned:
        findings.append(_finding(
            "F-CHOICE", "no_detected", tc_rel,
            "this project was ingested: the toolchain file needs [flags] with "
            "detected = true or false", _OWNER, rel=tc_rel))
    if detected and enabled is None:
        findings.append(_finding(
            "F-CHOICE", "no_enabled", tc_rel,
            "detected = true needs enabled beside it", _OWNER, rel=tc_rel))
    if enabled is False and not declined:
        findings.append(_finding(
            "F-CHOICE", "no_declined", tc_rel,
            "enabled = false without declined: the record says why flags are "
            "not wanted", _OWNER, rel=tc_rel))
    source = cleaned.get("source")
    if detected and isinstance(source, str) and source not in ("existing", "named"):
        findings.append(_finding(
            "F-CHOICE", "source_detected", tc_rel,
            f"detected = true with a source other than existing or named: {source!r}",
            _OWNER, rel=tc_rel))
    if source == "existing" and not detected:
        findings.append(_finding(
            "F-CHOICE", "existing_not_detected", tc_rel,
            'source = "existing" without detected = true', _OWNER, rel=tc_rel))
    for name in _CONTRACT_NAMES:
        contracts = cleaned.get("contracts")
        if enabled is True and isinstance(contracts, dict) and \
                name not in contracts:
            findings.append(_finding(
                "F-CHOICE", "no_contract_name", name,
                f"the contracts table lacks {name!r}, one of its four names",
                _OWNER, rel=tc_rel))
    if enabled is not True:
        return Outcome(tuple(findings), _metrics(state, ran))
    head = _head_safe(root, config, unmeasured, repo=repo)
    missing = required_empty({"flags": {"values": cleaned}}, CHOICE_REQUIRED)
    for key in missing:
        findings.append(_finding(
            "F-CHOICE", "required_empty", key,
            f"flags.{key} is empty, so F-CHOICE cannot measure: an approved "
            "proposal sets it, or a person writes it under [flags]",
            _OWNER, rel=tc_rel))
    _judge_contracts(root, cleaned, findings)
    _judge_decision_record(root, cleaned, detected, findings, unmeasured)
    _judge_patterns(cleaned, findings, unmeasured)
    _judge_globs(root, config, cleaned, head, findings, unmeasured, repo=repo)
    if not unmeasured and (not findings or not head):
        # ORCH-710: with no integration head the scan answers its zeros and
        # the nothing_matched clause even where the runbook clause has
        # spoken — a gate never passes on nothing measured, and an empty
        # tree measures
        counts = _scan_counts(root, config, head, detected, cleaned, findings,
                              unmeasured, repo=repo)
    else:
        counts = None
    # cannot measure is a failure: every unmeasured line is a finding too
    findings.extend(_rows_as_findings(unmeasured))
    return Outcome(tuple(findings), _metrics(state, ran, head=head, counts=counts,
                                             unmeasured=_lines(unmeasured)))


def _head_safe(root, config, unmeasured: list, check: str = "F-CHOICE",
               subject: str = "the integration head",
               repo: str = "") -> str:
    """The head's commit id; a git fault that is not the branch's absence,
    and the hub's own error for the member's site — a member not cloned
    (M4), one that is no checkout, an entry whose path is refused — is an
    unmeasured line under ``check``, naming the member with the plan's
    5.1 row 1 sentence (finding widen-hub-gates-r2-C2-1): never a crash,
    never a pass."""
    from ..hub import HubError

    try:
        # the base's two-argument call in a single project: flags-plan's
        # stand-in answers it (the widening's WR-hub-gates-TRIAL-1)
        return integration_head(root, config, repo=repo) if repo \
            else integration_head(root, config)
    except (*_faults(), HubError) as exc:
        _say(unmeasured, check, f"the integration head cannot be read: {exc}",
             subject=subject)
        return ""


def member_outcome(repo: str, exc: Exception, config,
                   check: str = "F-READY") -> Outcome:
    """One member's site fault as its flags Outcome — the one form the
    gates' member loops answer when the member's site cannot be resolved
    (finding widen-hub-gates-r2-C2-1): the unmeasured finding under
    ``check``, the member named with the plan's 5.1 row 1 sentence —
    never a crash, never a pass. ``exc`` is the
    :class:`~vsdd.hub.HubError` :func:`vsdd.state.hub.site` raised; the
    flags state is read from the configuration the caller already holds."""
    state, _flags = _flags_state(config)
    rows: list[tuple[str, str, str, str]] = []
    _say(rows, check, str(exc), subject=f"member {repo}")
    return Outcome(tuple(_rows_as_findings(rows)),
                   _metrics(state, [check], unmeasured=_lines(rows)))


def member_titled(name: str, row: dict) -> dict:
    """One member's finding titled for the member — ``<name>: <title>`` cut
    at the 160 the schema ``finding`` allows a title (finding
    co-final-product-433-C1-1): the gates' member loops title every member
    finding through this one form, so the plan's 5.1 row 1 sentence about a
    member directory of 40 characters and more cannot push the prefixed
    title past the schema."""
    return dict(row, title=f"{name}: {row.get('title', '')}"[:160])


def _judge_contracts(root, cleaned, findings: list) -> None:
    contracts = cleaned.get("contracts")
    if not isinstance(contracts, dict):
        return  # a missing contracts is D1's or required_empty's finding
    from ..state.catalogue import entries

    known = {entry.id for entry in entries(root, "contract")}
    for name, contract_id in contracts.items():
        if contract_id not in known:
            findings.append(_finding(
                "F-CHOICE", "no_contract", str(contract_id),
                f"the {name} contract {contract_id!r} names no contract artifact",
                _PRODUCT_OWNER, rel=".factory/specs/"))


def _judge_decision_record(root, cleaned, detected: bool, findings, unmeasured) -> None:
    decision = cleaned.get("decision")
    source = cleaned.get("source")
    standard = cleaned.get("standard")
    if not isinstance(decision, str) or not decision:
        return  # required_empty's finding
    from ..state.artifacts import ArtifactError, headings, load_artifact

    try:
        record = load_artifact(root, decision)
    except ArtifactError as exc:
        findings.append(_finding(
            "F-CHOICE", "no_decision_record", decision,
            f"the decision {decision!r} names no decision record: {exc}",
            _OWNER, rel=".factory/specs/"))
        return
    except _faults() as exc:
        _say(unmeasured, "F-CHOICE",
             f"the decision record cannot be read: {exc}",
             subject="the decision record")
        return
    if record.kind != "adr":
        findings.append(_finding(
            "F-CHOICE", "no_decision_record", decision,
            f"{decision!r} is a {record.kind} record, no decision record",
            _OWNER, rel=record.rel))
        return
    # D4: the headings are the artifacts library's own reader — any level,
    # code fences skipped (finding WR-flags-plan-8)
    present = headings(record.body)
    level_two = {text for level, text in present}
    for wanted, when in HEADINGS:
        if when == "detected" and not detected:
            continue
        if when == "standard" and standard not in ("partial", "none"):
            continue
        if when == "home-built" and source != "home-built":
            continue
        hit = next((text for text in level_two if text.casefold() == wanted.casefold()),
                   None)
        if hit is None:
            findings.append(_finding(
                "F-CHOICE", "no_heading", wanted,
                f"the decision record lacks the heading {wanted!r}", _OWNER,
                rel=record.rel))
            continue
        if not _text_under(record.body, wanted):
            findings.append(_finding(
                "F-CHOICE", "no_heading_text", wanted,
                f"the heading {wanted!r} of the decision record has no text "
                "under it", _OWNER, rel=record.rel))


def _text_under(body: str, wanted: str) -> bool:
    """D4, by one reader: the headings are
    :func:`vsdd.state.artifacts.heading_lines` — the one public walker,
    whose lines the walk takes by index, so no second rule stands beside it
    (findings WR-flags-plan-8, ORCH-259). The text under the wanted heading
    is any non-blank, non-heading line outside a code fence before the next
    heading of the heading's level or above; a deeper heading's section
    belongs to the parent and its text stands for the parent's. The text of
    a code fence is the fence's own, no section's prose."""
    from ..state.artifacts import heading_lines as read_heading_lines

    heads = read_heading_lines(body)
    place = next((ordinal for ordinal, (_index, _level, text) in enumerate(heads)
                  if text.casefold() == wanted.casefold()), None)
    if place is None:
        return False
    level = heads[place][1]
    walk = [(one[1], one[2]) for one in heads[place + 1:]]
    walked = 0
    seen = 0  # heading lines met so far, the wanted's own line included
    under = False
    fenced = False
    heading_at = {one[0] for one in heads}
    for number, line in enumerate(body.splitlines()):
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if not fenced and number in heading_at:
            if seen <= place:
                # before the wanted heading: its own line is here
                if seen == place:
                    pass  # the wanted heading itself: the text begins after
                seen += 1
                continue
            if walked < len(walk):
                nxt_level, _nxt_text = walk[walked]
                walked += 1
                if nxt_level <= level:
                    return under
            continue
        if fenced:
            continue
        if seen > place and stripped and not stripped.startswith("#"):
            under = True
    return under


def _judge_patterns(cleaned, findings, unmeasured) -> None:
    for key in ("read_patterns", "test_patterns", "definition_patterns",
                "bypass_patterns", "key_patterns"):
        rows = cleaned.get(key)
        if not isinstance(rows, list):
            continue
        for index, text in enumerate(rows):
            problem = ST.pattern_problem(key, str(text))
            if problem is not None:
                findings.append(_finding(
                    "F-CHOICE", "pattern", f"{key}[{index}]",
                    f"flags.{key}[{index}]: {problem.split(': ', 1)[1]}",
                    _OWNER, rel=".factory/specs/architecture/toolchain.toml"))


def _judge_globs(root, config, cleaned, head, findings, unmeasured,
                 repo: str = "") -> None:
    """The glob clauses of D3 — the sample check runs with or without a
    head — and the runbook clause: the runbook is judged by its path class
    always; with a head it must exist on that head, and with no head at
    all it is judged not on the integration head (finding
    WR-flags-plan-8)."""
    from ..project import path_class

    data = getattr(config, "data", config)
    every_file: list[str] = []
    source_files: set[str] = set()
    if head:
        try:
            from .scanner import files_at

            every_file = files_at(_git_at(root, repo), head)
            source_files = {
                name for name in every_file
                if path_class(root / name, root=root, config=data) == "source"
            }
        except _faults() as exc:
            _say(unmeasured, "F-CHOICE",
                 f"the head's files cannot be read: {exc}",
                 subject="the head's files")
            return
    for key in ("interface", "definitions"):
        rows = cleaned.get(key)
        if not isinstance(rows, list):
            continue
        for glob in rows:
            problem = _glob_problem(str(glob), every_file, source_files,
                                    root, config, "source")
            if problem:
                findings.append(_finding(
                    "F-CHOICE", "glob_class", str(glob), problem, _OWNER,
                    rel=".factory/specs/architecture/toolchain.toml"))
    runbook = cleaned.get("runbook")
    if isinstance(runbook, str) and runbook:
        got = path_class(root / runbook, root=root, config=data)
        if got != "docs":
            findings.append(_finding(
                "F-CHOICE", "runbook", runbook,
                f"the runbook {runbook!r} is no file of the path class docs",
                _OWNER, rel=".factory/specs/architecture/toolchain.toml"))
        elif head and runbook not in set(every_file):
            findings.append(_finding(
                "F-CHOICE", "runbook", runbook,
                f"the runbook {runbook!r} is not on the integration head",
                _OWNER, rel=".factory/specs/architecture/toolchain.toml"))
        elif not head and not unmeasured:
            # ORCH-710: with no integration head at all the runbook is not
            # on it; where the head cannot be read the clause is left to
            # the unmeasured line and never refuses on a guess
            findings.append(_finding(
                "F-CHOICE", "runbook", runbook,
                f"the runbook {runbook!r} is not on the integration head",
                _OWNER, rel=".factory/specs/architecture/toolchain.toml"))


class _ProposalConfig:
    """The proposal's values as the scan readers see them: the parse shape
    the loader builds, with the toolchain table in place of the project's
    and every other section of the project's configuration kept (the path
    classes read ``paths``)."""

    def __init__(self, config, values: dict):
        data = getattr(config, "data", config)
        base = dict(data) if isinstance(data, dict) else {}
        base["flags"] = {"state": "on", "values": dict(values),
                         "person": dict(values), "approved": {}, "repo": {}}
        self.data = base


def _scan_counts(root, config, head, detected: bool, cleaned, findings, unmeasured,
                 repo: str = ""):
    """D6: the counts over the head's ``source`` files, keyed and unkeyed
    from ``SCK.reads``, ``bypasses`` from ``SCK.bypasses``, each with
    ``rev`` the head. The patterns are the proposal's (plan 5.4.1: the
    table is a grant; the project's configuration may lag it). At a member
    the commit is listed and read in the member's own repository."""
    from . import story_checks as SCK

    if not head:
        # ORCH-710: an empty head measures at zeros, and with
        # ``detected = true`` the nothing_matched clause is judged as the
        # table reads — the patterns match nothing on an empty tree
        if detected:
            findings.append(_finding(
                "F-CHOICE", "nothing_matched", "read_patterns",
                "detected = true and the read and bypass patterns match nothing "
                "on the integration head", _OWNER,
                rel=".factory/specs/architecture/toolchain.toml"))
        return {"keyed": 0, "unkeyed": 0, "bypasses": 0}
    proposal_config = _ProposalConfig(config, cleaned)
    try:
        tree = _git_at(root, repo)
        found = SCK.reads(tree, proposal_config, repo=repo, rev=head)
        bypassed = SCK.bypasses(tree, proposal_config, repo=repo, rev=head)
    except _faults() as exc:
        _say(unmeasured, "F-CHOICE", f"the scan cannot run: {exc}",
             subject="the scan")
        return None
    for problem in list(found.problems) + list(bypassed.problems):
        _say(unmeasured, "F-CHOICE", str(problem), subject="the scan")
    if found.problems or bypassed.problems:
        return None
    keyed = sum(1 for item in found.items if item.key)
    unkeyed = sum(1 for item in found.items if not item.key)
    if detected and keyed + unkeyed + len(bypassed.items) == 0:
        findings.append(_finding(
            "F-CHOICE", "nothing_matched", "read_patterns",
            "detected = true and the read and bypass patterns match nothing "
            "on the integration head", _OWNER,
            rel=".factory/specs/architecture/toolchain.toml"))
    return {"keyed": keyed, "unkeyed": unkeyed, "bypasses": len(bypassed.items)}


# ------------------------------------------------------------ the plan part ---


def _judged_stories(root, cycle: str, stories: list[dict],
                    un_rows: list | None = None) -> list[dict]:
    """D8: the cycle's stories neither dropped, delivered nor descoped. A
    fault reading a story's unit decision keeps the story judged and adds
    an unmeasured line (finding WR-flags-plan-19); it is never read as
    ``not descoped`` quietly."""
    from ..state.decisions import story_done
    from ..state.story_unit import unit_decisions

    out = []
    for story in stories:
        if str(story["meta"].get("status", "")) == "dropped":
            continue
        if story_done(root, story["id"]):
            continue
        try:
            blocking = unit_decisions(root, cycle, story["id"]).get("blocking")
        except _faults() as exc:
            blocking = None  # no decision is not descoped
            if un_rows is not None:
                _say(un_rows, "F-REQUIRE",
                     f"the unit decision of {story['id']} cannot be read: "
                     f"{exc}", subject=story["id"], rel=story["rel"])
        if isinstance(blocking, dict) and str(blocking.get("status", "")) == "rejected":
            continue
        out.append(story)
    return out


def _judged_records(root, stories: list[dict],
                    story: str = "") -> tuple[list, list[tuple[str, str]]]:
    """The flag records ``active`` and not ``removed``, with the unreadable
    left out as ``(line, rel)`` unmeasured rows. With ``story``, only the
    records that story owns or names (plan D8; finding WR-flags-plan-2)."""
    from ..state.catalogue import entries
    from . import records as RC

    unmeasured: list[tuple[str, str]] = []
    named_flags: set[str] = set()
    if story:
        for row in stories:
            if row["id"] == story:
                named_flags.add(str(row["meta"].get("flag", "") or ""))
    kept = []

    def wanted(entry) -> bool:
        if not story:
            return True
        if str(entry.frontmatter.get("story", "")) == story:
            return True
        return str(entry.frontmatter.get("id", "")) in named_flags

    for entry in entries(root, "flag"):
        if not wanted(entry):
            continue
        if not entry.readable:
            unmeasured.append(
                (f"{entry.rel}: the flag record cannot be read", entry.rel))
            continue
        if str(entry.frontmatter.get("status", "active")) != "active":
            continue
        try:
            if RC.removed(root, str(entry.frontmatter.get("id", ""))):
                continue
        except _faults() as exc:
            unmeasured.append((f"{entry.rel}: {exc}", entry.rel))
            continue
        kept.append(entry)
    return kept, unmeasured


def plan(project, cycle: str, *, story: str = "", repo: str = "") -> Outcome:
    """F-RECORD's plan part, F-REQUIRE and F-READY over the whole plan or,
    with ``story``, that story and the records it owns or names (plan D8).
    At a member, ``repo`` measures once a member: the member's view governs
    and the git reads run over ``site.git`` (the widening's hub-gates)."""
    root = Path(project)
    # tagged unmeasured rows: (check, subject, rel, line), one row under the
    # check that could not measure, located at the file the line names
    # (finding WR-flags-plan-C1-3)
    un_rows: list[tuple[str, str, str, str]] = []
    from ..config import ConfigError

    try:
        config = _member_config(root, repo) or _load(root)
    except ConfigError:
        raise  # 3.1: the project configuration's own error leaves
    except _faults() as exc:
        _say(un_rows, "F-REQUIRE", f"the configuration cannot be read: {exc}",
             subject="the configuration")
        return Outcome(tuple(_rows_as_findings(un_rows)),
                       _metrics("off", ["F-REQUIRE"], unmeasured=_lines(un_rows)))
    state, flags = _flags_state(config)
    from ..gates.planlib import stories_of

    stories = stories_of(root, cycle)
    chosen = [one for one in stories if not story or one["id"] == story]
    judged = _judged_stories(root, cycle, chosen, un_rows)
    ran: list[str] = []
    exempt: list[dict] = []
    permanent: list[dict] = []
    would_require: list[str] = []
    findings: list[dict] = []
    on = state == "on"
    if _hub(config):
        # FP-6: a hub layout is hub-state's to build; never a quiet pass
        ran = ["F-REQUIRE"]
        _say(un_rows, "F-REQUIRE", _hub_guard(config),
             subject="hub layout")
        findings.extend(_rows_as_findings(un_rows))
        return Outcome(tuple(findings), _metrics(
            state, ran, unmeasured=_lines(un_rows)))
    if not on:
        ran = ["F-REQUIRE"]
        _require_off(root, config, state, cycle, judged, findings, would_require,
                     un_rows)
        findings.extend(_rows_as_findings(un_rows))
        return Outcome(tuple(findings), _metrics(
            state, ran, would_require=would_require, unmeasured=_lines(un_rows)))
    # the last fill's refusal leaves the plan unmeasured (RESOLUTIONS-state
    # P12, finding WR-flags-plan-3), filed under F-REQUIRE (C1-3)
    from .fill import memory

    refused = (memory(root) or {}).get("refused")
    if isinstance(refused, dict) and refused.get("error"):
        _say(un_rows, "F-REQUIRE",
             f"the last fill was refused: {refused.get('error')}",
             subject="the last fill", rel=".factory/factory.toml")
    records, record_unmeasured = _judged_records(root, chosen, story)
    for line, rel in record_unmeasured:
        _say(un_rows, "F-RECORD", line, subject=rel, rel=rel)
    if "F-RECORD" not in ran:
        ran.append("F-RECORD")
    _record_clauses(root, records, judged, stories, cycle, story, findings,
                    permanent, un_rows)
    if "F-REQUIRE" not in ran:
        ran.append("F-REQUIRE")
    _require_on(root, config, cycle, judged, story, findings, exempt, un_rows)
    if "F-READY" not in ran:
        ran.append("F-READY")
    _ready_clauses(root, config, cycle, judged, story, findings, un_rows,
                   repo=repo)
    # cannot measure is a failure: every unmeasured line is a finding too,
    # under its own check (finding WR-flags-plan-C1-3)
    findings.extend(_rows_as_findings(un_rows))
    return Outcome(tuple(findings), _metrics(
        state, ran, exempt=exempt, permanent=permanent, unmeasured=_lines(un_rows)))


def departures(project, cycle: str) -> list[dict]:
    """Every judged story's departure from ``flags.require``, a
    ``{story, departs, flag, reason}`` a row: ``exempt``, a story
    ``flags.require`` asks for with ``flag_exempt``; ``flagged``, one it
    does not ask for behind a flag. ``[]`` unless flags are on."""
    root = Path(project)
    # the store's or git's fault rises (finding WR-flags-plan-19): the
    # status shows it as an unreadable problem, it is never a quiet []
    config = _load(root)
    state, flags = _flags_state(config)
    if state != "on":
        return []
    values = flags.get("values", {})
    require = str(values.get("require", "high-risk"))
    from ..state.cycles import cycle_read
    from ..gates.planlib import stories_of

    record = cycle_read(root, cycle) or {}
    baseline = str(record.get("baseline", "") or "")
    out: list[dict] = []
    for story in _judged_stories(root, cycle, stories_of(root, cycle)):
        meta = story["meta"]
        front = meta
        behind = bool(front.get("flag", "")) and not front.get("flag_change")
        asked = _requires(require, meta, baseline)
        if asked and front.get("flag_exempt") and not behind:
            out.append({"story": story["id"], "departs": "exempt",
                        "flag": str(front.get("flag", "")),
                        "reason": str(front.get("flag_exempt", ""))})
        elif behind and not asked:
            out.append({"story": story["id"], "departs": "flagged",
                        "flag": str(front.get("flag", "")), "reason": ""})
    return out


def _requires(require: str, meta: dict, baseline: str) -> bool:
    from .settings import requires_flag

    try:
        return requires_flag(require, kind=str(meta.get("kind", "")),
                             criticality=str(meta.get("criticality", "")),
                             product_exists=bool(baseline))
    except ValueError:
        return False


def _require_off(root, config, state, cycle, judged, findings, would_require,
                 unmeasured) -> None:
    """F-REQUIRE's first refusal: while flags are not on, a story with
    ``flag``, ``flag_change``, ``flag_exempt`` or ``flag_irreversible``."""
    values = _values(config)
    require = str(values.get("require", "high-risk"))
    record = None
    from ..state.cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    baseline = str(record.get("baseline", "") or "")
    for story in judged:
        front = story["meta"]
        named = [key for key in ("flag", "flag_change", "flag_exempt",
                                 "flag_irreversible") if front.get(key)]
        if named:
            findings.append(_finding(
                "F-REQUIRE", "flag_key_off", story["id"],
                f"{story['id']}: {named[0]} is set, but flags are {state} here; "
                "remove the key", _STORY_WRITER, rel=story["rel"]))
        if _requires(require, front, baseline) and story["id"] not in would_require:
            would_require.append(story["id"])


def _values(config) -> dict:
    data = getattr(config, "data", config)
    flags = data.get("flags", {}) if isinstance(data, dict) else {}
    return flags.get("values", {}) if isinstance(flags, dict) else {}


def _require_on(root, config, cycle, judged, story: str, findings, exempt, unmeasured) -> None:
    """F-REQUIRE while flags are on: the keys' clauses over the judged
    stories and the records. The criterion, encoded-form and owner clauses
    run for a story behind a flag — ``flag`` and no ``flag_change`` (the
    table's row; finding WR-flags-plan-10)."""
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.cycles import cycle_read
    from ..state.decisions import story_done
    from ..state.catalogue import entries
    from . import records as RC
    from . import story_checks as SCK

    values = _values(config)
    require = str(values.get("require", "high-risk"))
    record = cycle_read(root, cycle) or {}
    baseline = str(record.get("baseline", "") or "")
    records_by_key = {}
    for entry in entries(root, "flag"):
        if entry.readable:
            records_by_key[str(entry.frontmatter.get("id", ""))] = entry
    for story_row in judged:
        front = story_row["meta"]
        story_id = story_row["id"]
        flag = str(front.get("flag", "") or "")
        change = str(front.get("flag_change", "") or "")
        behind = bool(flag) and not change
        if (front.get("flag_change") or front.get("flag_irreversible")) and not flag:
            findings.append(_finding(
                "F-REQUIRE", "change_without_flag", story_id,
                f"{story_id}: flag_change or flag_irreversible without flag",
                _STORY_WRITER, rel=story_row["rel"]))
        asked = _requires(require, front, baseline)
        if asked and behind and front.get("flag_exempt"):
            findings.append(_finding(
                "F-REQUIRE", "flag_and_exempt", story_id,
                f"{story_id}: flag and flag_exempt at once", _STORY_WRITER,
                rel=story_row["rel"]))
        elif asked and not behind and not front.get("flag_exempt"):
            findings.append(_finding(
                "F-REQUIRE", "required_no_flag", story_id,
                f"{story_id} must ship behind a flag (flags.require is "
                f"{require}): name one in flag, or give flag_exempt: <reason>",
                _STORY_WRITER, rel=story_row["rel"]))
        elif front.get("flag_exempt") and not behind:
            exempt.append({"story": story_id, "reason": str(front.get("flag_exempt", ""))})
        if flag:
            entry = records_by_key.get(flag)
            if entry is None:
                findings.append(_finding(
                    "F-REQUIRE", "no_record", story_id,
                    f"{story_id}: the flag {flag!r} names no record",
                    _STORY_WRITER, rel=story_row["rel"]))
            else:
                # a flag that names a dropped or removed record is refused
                # (finding WR-flags-plan-10)
                if str(entry.frontmatter.get("status", "active")) != "active":
                    findings.append(_finding(
                        "F-REQUIRE", "record_dropped", story_id,
                        f"{story_id}: the flag {flag!r}'s record is "
                        f"{entry.frontmatter.get('status')!r}, not active",
                        _STORY_WRITER, rel=story_row["rel"]))
                else:
                    try:
                        gone = RC.removed(root, flag)
                    except _faults() as exc:
                        _say(unmeasured, "F-REQUIRE",
                             f"the record {flag!r} cannot be read: {exc}",
                             subject=flag, rel=getattr(entry, "rel", ""))
                        gone = False
                    if gone:
                        findings.append(_finding(
                            "F-REQUIRE", "record_removed", story_id,
                            f"{story_id}: the flag {flag!r}'s record is removed",
                            _STORY_WRITER, rel=story_row["rel"]))
        if behind:
            _behind_clauses(root, story_row, flag, front, findings, records_by_key,
                            unmeasured)
            entry = records_by_key.get(flag)
            if entry is not None:
                owner = str(entry.frontmatter.get("story", "") or "")
                if owner and owner != story_id:
                    if not story_done(root, owner) and owner not in _chain_ids(
                            root, story_row, judged):
                        findings.append(_finding(
                            "F-REQUIRE", "owner_not_reached", story_id,
                            f"{story_id}: the flag {flag!r}'s owning story "
                            f"{owner} is neither delivered nor in its "
                            "depends_on chain", _STORY_WRITER, rel=story_row["rel"]))
                encoded = RC.encoded_form(flag)
                if encoded:
                    for other_key, other in records_by_key.items():
                        if other_key != flag and RC.encoded_form(other_key) == encoded:
                            findings.append(_finding(
                                "F-REQUIRE", "encoded_collision", story_id,
                                f"{story_id}: the flag {flag!r}'s encoded form is "
                                f"also {other_key!r}'s", _STORY_WRITER,
                                rel=story_row["rel"]))
                            break
                try:
                    artifact = load_artifact(root, story_id)
                except ArtifactError:
                    artifact = None
                except _faults() as exc:
                    _say(unmeasured, "F-REQUIRE",
                         f"the story {story_id} cannot be read: {exc}",
                         subject=story_id, rel=story_row["rel"])
                    artifact = None
                if artifact is not None:
                    texts = SCK.criteria_texts(artifact.body)
                    criterion_hit = any(
                        SCK.names_flag_off(text) for text in texts.values())
                    if not criterion_hit:
                        findings.append(_finding(
                            "F-REQUIRE", "no_flag_off", story_id,
                            f"{story_id}: no acceptance criterion whose text "
                            "contains flag off", _STORY_WRITER,
                            rel=story_row["rel"]))
        if change == "enable" and str(front.get("kind", "")) != "feature":
            findings.append(_finding(
                "F-REQUIRE", "enable_feature", story_id,
                f"{story_id}: flag_change: enable on a story whose kind is not "
                "feature", _STORY_WRITER, rel=story_row["rel"]))
        if change in ("remove", "withdraw") and str(front.get("kind", "")) != "fix":
            findings.append(_finding(
                "F-REQUIRE", "remove_fix", story_id,
                f"{story_id}: a story that removes a flag whose kind is not fix",
                _STORY_WRITER, rel=story_row["rel"]))


def _behind_clauses(root, story_row, flag, front, findings, records_by_key, unmeasured):
    from ..state.story_unit import kind_has_red_gate

    story_id = story_row["id"]
    if not kind_has_red_gate(str(front.get("kind", ""))):
        findings.append(_finding(
            "F-REQUIRE", "no_red_gate", story_id,
            f"{story_id}: the kind {front.get('kind', '')} has no red gate, so "
            "both flag states cannot be evidenced", _STORY_WRITER,
            rel=story_row["rel"]))
    entry = records_by_key.get(flag)
    if entry is not None and entry.frontmatter.get("type") != "boolean":
        findings.append(_finding(
            "F-REQUIRE", "not_boolean", story_id,
            f"{story_id}: the flag {flag!r}'s type is "
            f"{entry.frontmatter.get('type')!r}, not boolean", _STORY_WRITER,
            rel=story_row["rel"]))


def _chain_ids(root, story_row, judged) -> set[str]:
    """D10: every story reached over ``depends_on``, itself and dropped
    stories left out, a ring walked once."""
    seen: set[str] = set()
    queue = [story_row["id"]]
    by_id = {story["id"]: story for story in judged}
    while queue:
        current = queue.pop()
        if current in seen:
            continue
        seen.add(current)
        story = by_id.get(current)
        if story is None:
            continue
        if str(story["meta"].get("status", "")) == "dropped":
            continue
        depends = story["meta"].get("depends_on", [])
        if isinstance(depends, str):
            depends = [one.strip() for one in depends.split(",") if one.strip()]
        queue.extend(str(one) for one in depends or ())
    return seen


def _record_clauses(root, records, judged, all_stories, cycle, story, findings,
                    permanent, unmeasured) -> None:
    """F-RECORD's plan part (tables/flag-checks.toml), for a record with
    ``origin: new``; every record's lifetime clauses. The owner is looked
    up among all story artifacts — a delivered owner stands, a dropped one
    is ``dropped_owner``, one not behind the flag is ``not_behind``
    (finding WR-flags-plan-2); a judged ``after:`` names a live story or
    epic (finding WR-flags-plan-11)."""
    from ..state.artifacts import ArtifactError, load_artifact
    from . import records as RC

    stories_by_id = {one["id"]: one for one in all_stories}

    def owner_state(key: str, owner: str) -> str:
        """``absent``, ``dropped``, ``not_behind``, ``unreadable`` or
        ``behind``, judged among every story artifact of the plan."""
        row = stories_by_id.get(owner)
        if row is not None:
            meta = row["meta"]
        else:
            try:
                artifact = load_artifact(root, owner)
            except ArtifactError:
                return "absent"
            except _faults() as exc:
                _say(unmeasured, "F-RECORD",
                     f"the story {owner} cannot be read: {exc}", subject=owner,
                     rel=_story_rel(root, owner))
                return "unreadable"
            meta = artifact.frontmatter
        if str(meta.get("status", "")) == "dropped":
            return "dropped"
        if str(meta.get("flag", "") or "") != key:
            return "not_behind"
        return "behind"

    encoded_seen: dict[str, str] = {}
    for entry in records:
        front = entry.frontmatter
        key = str(front.get("id", ""))
        origin = str(front.get("origin", "new"))
        lifetime = str(front.get("lifetime", ""))
        ftype = str(front.get("type", ""))
        default = front.get("default")
        if origin == "new":
            from ..flags.records import TIDY_RE

            if not TIDY_RE.fullmatch(key):
                findings.append(_finding(
                    "F-RECORD", "untidy", key,
                    f"the key {key!r} is outside the tidy form", _STORY_WRITER,
                    rel=entry.rel))
            encoded = RC.encoded_form(key)
            if encoded and encoded in encoded_seen and encoded_seen[encoded] != key:
                findings.append(_finding(
                    "F-RECORD", "encoded", key,
                    f"the key {key!r}'s encoded form is also "
                    f"{encoded_seen[encoded]!r}'s", _STORY_WRITER, rel=entry.rel))
            else:
                encoded_seen.setdefault(encoded, key)
            owner = str(front.get("story", "") or "")
            if not owner:
                findings.append(_finding(
                    "F-RECORD", "no_story", key,
                    f"the record {key!r} names no owning story", _STORY_WRITER,
                    rel=entry.rel))
            else:
                state_of_owner = owner_state(key, owner)
                if state_of_owner == "absent":
                    findings.append(_finding(
                        "F-RECORD", "no_story", key,
                        f"the record {key!r}'s story {owner!r} names no story of "
                        "the plan", _STORY_WRITER, rel=entry.rel))
                elif state_of_owner == "dropped":
                    findings.append(_finding(
                        "F-RECORD", "dropped_owner", key,
                        f"the record {key!r}'s owning story is dropped",
                        _STORY_WRITER, rel=entry.rel))
                elif state_of_owner == "not_behind":
                    findings.append(_finding(
                        "F-RECORD", "not_behind", key,
                        f"the record {key!r}'s story {owner!r} is not behind "
                        "this flag", _STORY_WRITER, rel=entry.rel))
            if ftype == "unknown":
                findings.append(_finding(
                    "F-RECORD", "type_unknown", key,
                    f"the record {key!r}: type unknown on a new record",
                    _STORY_WRITER, rel=entry.rel))
            if lifetime == "unknown":
                findings.append(_finding(
                    "F-RECORD", "lifetime_unknown", key,
                    f"the record {key!r}: lifetime unknown on a new record",
                    _STORY_WRITER, rel=entry.rel))
            if default is None or default == "":
                findings.append(_finding(
                    "F-RECORD", "no_default", key,
                    f"the record {key!r} has no default", _STORY_WRITER,
                    rel=entry.rel))
            elif not _parses_as(ftype, default):
                findings.append(_finding(
                    "F-RECORD", "default_type", key,
                    f"the record {key!r}'s default {default!r} does not parse "
                    f"as {ftype}", _STORY_WRITER, rel=entry.rel))
            if lifetime == "temporary" and (ftype != "boolean"
                                            or _boolean_of(default) is not False):
                findings.append(_finding(
                    "F-RECORD", "temporary_false", key,
                    f"the record {key!r}: a temporary flag is boolean with the "
                    "default false", _STORY_WRITER, rel=entry.rel))
            if lifetime == "permanent":
                reasons = (str(front.get("permanent_because", "") or ""),
                           str(front.get("default_because", "") or ""))
                if not reasons[0] or not reasons[1]:
                    findings.append(_finding(
                        "F-RECORD", "permanent_reasons", key,
                        f"the record {key!r}: a permanent flag says "
                        "permanent_because and default_because", _STORY_WRITER,
                        rel=entry.rel))
                else:
                    permanent.append({
                        "key": key,
                        "permanent_because": _cut_text(reasons[0]),
                        "default_because": _cut_text(reasons[1]),
                    })
        if lifetime == "temporary":
            raw = front.get("remove_when")
            if not raw:
                findings.append(_finding(
                    "F-RECORD", "no_remove_when", key,
                    f"the record {key!r}: a temporary flag says remove_when",
                    _STORY_WRITER, rel=entry.rel))
            else:
                try:
                    parsed = remove_when(str(raw))
                except _faults() as exc:  # the grammar's refusal
                    findings.append(_finding(
                        "F-RECORD", "remove_when", key,
                        f"the record {key!r}: {exc}", _STORY_WRITER, rel=entry.rel))
                else:
                    if parsed[0] == "after":
                        _after_state(root, key, parsed[1], findings, unmeasured)
        elif lifetime == "permanent" and front.get("remove_when"):
            findings.append(_finding(
                "F-RECORD", "permanent_remove_when", key,
                f"the record {key!r}: a permanent flag carries no remove_when",
                _STORY_WRITER, rel=entry.rel))


def _story_rel(root, ident: str) -> str:
    """The registry's rel of the story or epic ``ident``, ``""`` when the
    registry names none (finding WR-flags-plan-C1-3): the unmeasured line
    of an unreadable story is located at the story's file when the story is
    known."""
    from ..state.catalogue import entries

    for kind in ("story", "epic"):
        for entry in entries(root, kind):
            if str(entry.id or entry.frontmatter.get("id", "")) == ident:
                return entry.rel
    return ""


def _after_state(root, key: str, ident: str, findings, unmeasured) -> None:
    """F-RECORD's judged ``after:``: the id names a story or an epic of the
    registry, a live one; an epic all of whose stories are dropped is
    refused (finding WR-flags-plan-11)."""
    from ..state.artifacts import ArtifactError, load_artifact

    try:
        artifact = load_artifact(root, ident)
    except ArtifactError:
        findings.append(_finding(
            "F-RECORD", "after_unknown", key,
            f"the record {key!r}: remove_when's after: names no story or "
            f"epic {ident!r}", _STORY_WRITER, rel=f"{ident}"))
        return
    except _faults() as exc:
        _say(unmeasured, "F-RECORD", f"the story {ident} cannot be read: {exc}",
             subject=ident, rel=_story_rel(root, ident))
        return
    if str(artifact.frontmatter.get("status", "")) == "dropped":
        findings.append(_finding(
            "F-RECORD", "after_dropped", key,
            f"the record {key!r}: remove_when's after: names the dropped "
            f"{ident!r}", _STORY_WRITER, rel=f"{ident}"))
        return
    if artifact.kind == "epic":
        # the epic's stories are the story files of its group directory
        group = f".factory/stories/{ident}/"
        dropped = 0
        total = 0
        from ..state.catalogue import entries

        for entry in entries(root, "story"):
            if not str(entry.rel).startswith(group):
                continue
            total += 1
            if str(entry.frontmatter.get("status", "")) == "dropped":
                dropped += 1
        if total and dropped == total:
            findings.append(_finding(
                "F-RECORD", "after_epic_dropped", key,
                f"the record {key!r}: remove_when's after: names the epic "
                f"{ident!r}, all of whose stories are dropped",
                _STORY_WRITER, rel=f"{ident}"))


def _boolean_of(default):
    """ORCH-360: the boolean a record's ``default`` cell carries, read the
    way the record's other readers read it (D7): a parsed boolean is
    itself, and the text ``true`` or ``false`` — the two words D7 names, in
    that spelling, which is what the record's writers emit and the
    landed readers (:mod:`flags.story_checks`, :mod:`flags.tree_checks`)
    compare against — is its value; anything else reads as no boolean
    (``None``). The cell is text of one grammar (``str?``): a flag has
    four types and one cell, so the default rides as text and is parsed
    here, never typed by the cell."""
    if isinstance(default, bool):
        return default
    if default == "true":
        return True
    if default == "false":
        return False
    return None


def _parses_as(ftype: str, default) -> bool:
    """D7: ``boolean`` (``true``, ``false``), ``number`` (``float()``
    takes it), ``structure`` (``json.loads`` gives an object or a list) or
    ``string`` (any text). The parsed value or the text of the two words
    parses (ORCH-360: the record's default is text)."""
    if ftype == "boolean":
        return _boolean_of(default) is not None
    if ftype == "number":
        try:
            float(default)
            return True
        except (TypeError, ValueError):
            return False
    if ftype == "structure":
        if isinstance(default, (dict, list)):
            return True
        if isinstance(default, str):
            try:
                parsed = json.loads(default)
            except ValueError:
                return False
            return isinstance(parsed, (dict, list))
        return False
    if ftype == "string":
        return isinstance(default, str)
    return False


def _ready_clauses(root, config, cycle, judged, story, findings, unmeasured,
                   repo: str = "") -> None:
    """F-READY: the chain reaches what the integration head still lacks.
    For every story behind a flag: where no head file matches
    ``flags.interface``, the clause is refused unless a story of the story's
    D10 chain — itself and dropped stories left out — cites a contract id
    of ``flags.contracts``; where ``flags.runbook`` is not on the head,
    unless a ``docs`` story of the chain cites
    ``contracts['kill_switch']``. What the story itself cites plays no part
    in either (finding WR-flags-plan-7). A story of a kind other than
    ``docs`` that cites a contract of the table without ``security: true``
    is refused, the key read as the boolean the frontmatter reader gives
    (finding WR-flags-plan-C1-1)."""
    values = _values(config)
    interface = [str(one) for one in (values.get("interface") or ())]
    contracts = values.get("contracts") or {}
    # the table maps a contract's name to the id the story cites
    contract_ids = {str(one) for one in contracts.values()} if isinstance(
        contracts, dict) else set()
    runbook = str(values.get("runbook", "") or "")
    # M3 for the plan checks (finding WR-flags-plan-3): a key the check
    # reads that F-CHOICE requires and finds empty is unmeasured, never a
    # quiet pass; filed under F-READY (finding WR-flags-plan-C1-3)
    for name, read in (("interface", interface), ("runbook", runbook),
                       ("contracts", sorted(contract_ids))):
        if not read:
            _say(unmeasured, "F-READY",
                 f"flags.{name} is empty, so F-READY cannot measure: an "
                 "approved proposal sets it, or a person writes it under "
                 "[flags]", subject=f"flags.{name}")
    from ..globs import glob_regex

    head = _head_safe(root, config, unmeasured, check="F-READY", repo=repo)
    head_files: set[str] = set()
    if head:
        try:
            from .scanner import files_at

            head_files = set(files_at(_git_at(root, repo), head))
        except _faults() as exc:
            _say(unmeasured, "F-READY",
                 f"the integration head cannot be listed: {exc}",
                 subject="the integration head")
    interface_hit = any(
        glob_regex(one).fullmatch(name)
        for one in interface
        for name in head_files
    ) if interface else False
    runbook_there = bool(runbook) and runbook in head_files
    judged_by_id = {one["id"]: one for one in judged}
    cited_cache: dict[str, set[str]] = {}

    def cited_of(row_id: str) -> set[str]:
        if row_id not in cited_cache:
            row = judged_by_id.get(row_id)
            cited_cache[row_id] = _cited_contracts(root, row, unmeasured) \
                if row is not None else set()
        return cited_cache[row_id]

    kill_switch_id = str(contracts.get("kill_switch", "")) if isinstance(
        contracts, dict) else ""
    chains: dict[str, set[str]] = {}
    for story_row in judged:
        front = story_row["meta"]
        flag = str(front.get("flag", "") or "")
        behind = bool(flag) and not front.get("flag_change")
        story_id = story_row["id"]
        if front.get("kind", "") != "docs":
            cited = cited_of(story_id)
            for contract in sorted(cited & contract_ids):
                if front.get("security") is not True:
                    findings.append(_finding(
                        "F-READY", "contract_security", story_id,
                        f"{story_id}: cites the contract {contract}, one of "
                        "flags.contracts, without security: true",
                        _STORY_WRITER, rel=story_row["rel"]))
        if not behind:
            continue
        if story_id not in chains:
            chains[story_id] = _chain_ids(root, story_row, judged)
        others = sorted(chains[story_id] - {story_id})
        if not interface_hit and not any(
                cited_of(other) & contract_ids for other in others):
            findings.append(_finding(
                "F-READY", "interface_lacking", story_id,
                f"{story_id}: the interface is still lacking on the "
                "integration head, and no story of its chain cites one of "
                "the flag's contracts",
                _STORY_WRITER, rel=story_row["rel"]))
        if not runbook_there and not any(
                judged_by_id[other]["meta"].get("kind", "") == "docs"
                and kill_switch_id in cited_of(other)
                for other in others if other in judged_by_id):
            findings.append(_finding(
                "F-READY", "runbook_lacking", story_id,
                f"{story_id}: the runbook is not on the integration head, "
                "and no docs story of its chain cites the kill_switch "
                "contract",
                _STORY_WRITER, rel=story_row["rel"]))


def _cited_contracts(root, story_row, unmeasured) -> set[str]:
    """The contract ids the story's acceptance criteria cite (the artifacts
    library's own reader, gate-plan's one home)."""
    from ..state.artifacts import ArtifactError, criteria, load_artifact

    try:
        artifact = load_artifact(root, story_row["id"])
    except ArtifactError:
        return set()
    except _faults() as exc:
        _say(unmeasured, "F-READY",
             f"the story {story_row['id']} cannot be read: {exc}",
             subject=story_row["id"], rel=story_row["rel"])
        return set()
    cited: set[str] = set()
    for _ac, identifiers in criteria(artifact.body):
        cited.update(str(one) for one in identifiers)
    return cited

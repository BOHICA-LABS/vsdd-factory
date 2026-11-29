"""The ingest gate (commands/gate-ingest.md): measures the ingest coverage
and the baseline record of an existing codebase. One gate, one module: the
records' registry imports ``gate_<name>.py`` by file name and calls what it
registers here.

The coverage is counted in the calling process at every call (D9); the
baseline itself is measured by one job, keyed by the integration head, whose
work is :func:`vsdd.gates.baseline.take_work` — every call starts that job,
which takes only the parts that can still rise, so at a steady state only the
coverage is counted again (the widen plan's O1). A measured call ends by
writing the relay record ``{gate: ingest, subject: ingest, sha, passed}``
through ``evidence_write`` (D11), which is what the ``step-results`` rule
checks.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import gatelib
from .gatelib import Refused, not_attempted, record_path

__all__ = ["measure"]

#: The share of source files a citation must name for the gate to pass (D9;
#: the planning open question, answered with the constant by decision D40).
COVERAGE_MIN = 0.8

#: The analysis files an ingest reads: ``*.md`` directly under here.
ANALYSIS_DIR = ".factory/analysis/codebase"

_RELAY = {"gate": "ingest", "subject": "ingest"}

_BACKTICK_RE = re.compile(r"`([^`\n]+)`")
_LINE_RANGE_RE = re.compile(r"^(.+?):\d+(?:-\d+)?$")


def measure(project, subject: str, run: str, *, wait: int | None = None, retry: str = "",
            session_id: str | None = None) -> dict:
    """The ingest gate's measurement (plan ``wave-2/baseline.md`` 3.4): the
    coverage in this process, the baseline through its job. The subject given
    is ignored — the gate answers and records under ``ingest`` (D11).
    ``wait=0`` answers pending at once; ``None`` is the default 100
    seconds."""
    from ..state import runs
    from ..state.store import StoreRefused, root_of as _root

    del subject  # D11: the subject given is ignored
    root = _root(project)
    try:
        record = runs.run_require(root, run)
        if record.get("workflow") != "ingest":
            raise Refused(
                f"run {run!r} is a {record.get('workflow') or '?'} run, not an ingest run"
            )
        config = _project_config(root)
        _refuse_hub(config)
        _refuse_approved(root)
        head = _integration_head(root, config)
    except Refused as exc:
        return not_attempted("ingest", "ingest", str(exc))
    except StoreRefused as exc:  # the run's store refusing
        return not_attempted("ingest", "ingest", str(exc))
    cov = coverage(root, head)
    _texts, unreadable = _analysis_texts(root)
    passed = not unreadable and cov["share"] >= COVERAGE_MIN
    failures: list[str] = []
    if not passed:
        failures = ([f"an analysis file cannot be read: {unreadable[0]}"] if unreadable
                    else [_share_failure(cov)])
    outcome = _baseline_attach(root, run, head, wait=wait, retry=retry,
                               session_id=session_id)
    if outcome.pending:
        return dict(outcome.output)  # the pending object alone
    taken, error = _baseline_answer(head, outcome.output)
    if error:
        return not_attempted("ingest", "ingest", error, sha=head)
    metrics = {
        **cov,
        "baseline": taken,
    }
    try:
        _relay(root, head, passed)
    except StoreRefused as exc:
        # a refused relay record is no pass: the step-results rule would
        # refuse the result behind the gate's back (the review's finding 15)
        return not_attempted("ingest", "ingest",
                             f"the relay record was refused: {exc.code}", sha=head)
    return gatelib.result(
        "ingest",
        "ingest",
        head,
        passed=passed,
        failures=failures,
        metrics=metrics,
        evidence_path=record_path(root, "ingest", "ingest", head),
    )


def _share_failure(cov: dict) -> str:
    if cov["total"] == 0:
        return "no source file: the cited share cannot be met"
    if cov["cited"] == 0:
        return (f"no analysis file cites a source file: the cited share is 0 "
                f"of {cov['total']}; the gate passes at {COVERAGE_MIN}")
    return (f"the cited share is {cov['share']} ({cov['cited']} of {cov['total']}); "
            f"the gate passes at {COVERAGE_MIN}")


# --------------------------------------------------------------------------
# The refusals


def _project_config(root):
    from ..config import ConfigError, load

    try:
        return load(Path(root) / ".factory" / "factory.toml")
    except ConfigError as exc:
        raise Refused(f"the configuration is invalid: {exc}") from exc


def _refuse_hub(config) -> None:
    if config.get("project", "layout") == "hub":
        raise Refused(
            "the project is a hub: gate ingest measures one repository, so it runs in "
            "a repository's own checkout, never at the hub"
        )


def _refuse_approved(root) -> None:
    from ..state.decisions import spec_approved

    approved, _detail = spec_approved(root)
    if approved:
        raise Refused(
            "the specification is approved: the ingest gate measures an existing "
            "codebase before its specification settles, not after"
        )


def _integration_head(root, config) -> str:
    from ..state.store import StoreRefused, git

    integration = config.get("branches", "integration")  # no fallback (finding 15)
    try:
        return git(root, "rev-parse", "--verify", f"refs/heads/{integration}").strip()
    except StoreRefused as exc:
        raise Refused(f"no local integration branch {integration!r} to measure: {exc}") from exc


# --------------------------------------------------------------------------
# The coverage (D9)


def coverage(root, head: str) -> dict:
    """The cited share of the source files at ``head`` (D9): total, the files
    of ``git ls-tree -r -z --name-only <head>`` in class ``source``; cited,
    those a citation names in a ``*.md`` directly under :data:`ANALYSIS_DIR`.
    ``uncited`` is cut to 200 names, ``uncited_total`` is the whole count."""

    listed = _source_files(root, head)
    cited = citations(root, set(listed))
    total = len(listed)
    uncited = sorted(set(listed) - cited)
    return {
        "share": (len(cited) / total) if total else 0.0,
        "cited": len(cited),
        "total": total,
        "threshold": COVERAGE_MIN,
        "uncited": uncited[:200],
        "uncited_total": len(uncited),
    }


def _source_files(root, head: str) -> list[str]:
    """Every path of the commit in class ``source``, exactly as ``git
    ls-tree -z`` prints it (a path may hold spaces and non-ASCII)."""
    from .. import project as project_mod
    from ..state.store import git

    raw = git(root, "ls-tree", "-r", "-z", "--name-only", head)
    names = [one for one in raw.split("\0") if one]
    if not names:
        return []
    config = _project_config_or_none(root)
    out = []
    for path in names:
        if project_mod.path_class(Path(root) / path, root=Path(root),
                                  config=config) == "source":
            out.append(path)
    return out


def _project_config_or_none(root):
    from ..config import ConfigError, load

    try:
        return load(Path(root) / ".factory" / "factory.toml")
    except ConfigError:
        return None


def citations(root, listed: set[str]) -> set[str]:
    """The cited files (5.4 (1)): a citation is the text between two
    backticks on one line, holding no backtick, less one suffix
    ``:<digits>`` or ``:<digits>-<digits>``, equal to a listed path; nothing
    else cites."""
    texts, _unreadable = _analysis_texts(root)
    return cite_from(texts, listed)


def cite_from(texts, listed: set[str]) -> set[str]:
    """The cited files of given texts — the one reader, shared with the
    differential test's second reader (5.4 (1)). Lines are split on ``\\n``
    only (the review's finding 17 part 1): ``splitlines`` would break a
    citation at a form feed or a line separator, which is inside a line."""
    cited: set[str] = set()
    for text in texts:
        for line in text.split("\n"):
            for span in _BACKTICK_RE.findall(line.rstrip("\r")):
                match = _LINE_RANGE_RE.match(span)
                path = match.group(1) if match else span
                if path in listed:
                    cited.add(path)
    return cited


def _analysis_texts(root) -> tuple[list[str], list[str]]:
    """The analysis texts and the names that cannot be read (3.4's row: the
    gate fails naming one; the review's finding 6). Decoding is strict — a
    file that is not UTF-8 cannot be read."""
    directory = Path(root) / ANALYSIS_DIR
    if not directory.is_dir():
        return [], []
    texts: list[str] = []
    unreadable: list[str] = []
    for path in sorted(directory.glob("*.md")):
        if not path.is_file():
            continue
        try:
            texts.append(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            unreadable.append(f"{path.name} ({exc})")
    return texts, unreadable


# --------------------------------------------------------------------------
# The baseline job


def _baseline_attach(root, run: str, head: str, *, wait, retry, session_id):
    """Attach to the ``baseline take`` job keyed by the head (3.4)."""
    from . import jobs

    job = jobs.JobSpec(
        command="baseline take",
        subject="ingest",
        commit=head,
        work="vsdd.gates.baseline:take_work",
        args={"name": "ingest", "commit": head},
        error_shape={"gate": "ingest"},
        session_id=session_id,
    )
    if not retry:
        retry = f"vsdd gate ingest --run {run}"
    return jobs.attach(root, job, wait=wait, retry=retry)


def _baseline_answer(head: str, output: dict) -> tuple[dict, str]:
    """The job's answer: ``take``'s object, or the error line of a job that
    failed or a record that was refused (3.4's last row)."""
    if output.get("ok"):
        return output, ""
    normalized = gatelib.normalize("ingest", "ingest", head, output)
    return {}, str(normalized.get("error") or "the baseline job failed")


def _relay(root, head: str, passed: bool) -> None:
    """Write the relay record (D11): what ``step-results`` checks. A refused
    relay rises: the caller answers ``not_attempted`` (the plan's row for a
    refused record), never an ``ok`` the relay does not back."""
    from ..state.gate_evidence import evidence_write

    evidence_write(root, {**_RELAY, "sha": head, "passed": bool(passed)})


from ..state.gate_evidence import register_gate  # noqa: E402 - the registry

register_gate("ingest", measure)

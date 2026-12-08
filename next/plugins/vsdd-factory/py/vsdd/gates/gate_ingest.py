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
            session_id: str | None = None, repo: str = "") -> dict:
    """The ingest gate's measurement (plan ``wave-2/baseline.md`` 3.4): the
    coverage in this process, the baseline through its job. The subject given
    is ignored — the gate answers and records under ``ingest`` (D11).
    At a hub (the widening's hub-gates) one run measures every member with
    the joined answer, or the member ``repo`` names alone; a member's
    baseline is D4's ``ingest.<repo>``. The refusal on an approved
    specification is not asked of a member's own project run that holds
    the amendment — its record reads the store's own ``amendment`` true,
    its repository names a member of the hub's file, its subject is
    that member's name, and no other member is named at the call — and of
    no other run (ORCH-903, (3a) as narrowed by ORCH-1377;
    commands/gate-ingest.md): the amendment's run is measured at that
    member alone, and a caller's ``repo`` that names another member is the
    base's refusal. ``wait=0`` answers pending at once; ``None`` is the
    default 100 seconds."""
    from ..hub import HubError, is_hub, names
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
        # The amendment's run (ORCH-903, the ruling's (3a) as narrowed by
        # ORCH-1377): the refusal on an approved specification is asked of
        # every run but a member's own project run that holds the
        # amendment, and of that run only where all four hold: the run's
        # own record, read through the store's own reader as today, holds
        # the amendment as the store's own true; its repository names a
        # member of the hub's file as the configuration read here holds
        # it; its subject is that member's name; and the caller's repo, if
        # one is typed, names that member too. Every other run — a
        # reference run opened beside --repo, a hub-level run, a run
        # opened by --subject, a run whose member has left the hub's file,
        # a run whose record was forged, a single project's run, the
        # amendment's run typed beside another member's --repo — answers
        # the refusal exactly as on the base, before any site is built
        # (K1: no argument, no environment variable and no file a caller
        # names makes a run an amendment's). Measured at that member alone.
        repository = str(record.get("repository", "") or "")
        if (record.get("amendment") is not True
                or repository not in (names(config) if is_hub(config) else ())
                or str(record.get("subject", "") or "") != repository
                or (repo and repo != repository)):
            _refuse_approved(root)
        sites = _sites(root, config, repo,
                       repository=str(record.get("repository", "") or ""))
    except Refused as exc:
        return not_attempted("ingest", "ingest", str(exc))
    except StoreRefused as exc:  # the run's store refusing
        return not_attempted("ingest", "ingest", str(exc))
    except HubError as exc:  # a hub refusal: carried for the exit mapping
        from . import hubgate

        return hubgate.carry(not_attempted("ingest", "ingest", exc.message), exc.code)
    results = []
    for site in sites:
        try:
            answer = _measure_one(root, run, site, wait=wait, retry=retry,
                                  session_id=session_id)
        except (Refused, StoreRefused) as exc:
            answer = not_attempted("ingest", "ingest", str(exc))
        except HubError as exc:  # a member's own state: carried likewise
            from . import hubgate

            answer = hubgate.carry(not_attempted("ingest", "ingest", exc.message),
                                   exc.code)
        answer["repo"] = site.name
        results.append(answer)
    if len(sites) == 1 and not sites[0].name:
        return results[0]
    if len(results) == 1:
        return results[0]
    return _joined(root, results)


def _joined(root, results: list) -> dict:
    """The joined ingest answer (the plan's 3.1): one evidence record at the
    hub head — the relay the step-results rule reads, which a joined answer
    owed and lacked (the widening's WR-hub-gates-4) — and the coverage keys
    beside ``metrics.repos``, so ``ingest.js``'s coverage step reads the
    join as it reads one member's."""
    from ..config import ConfigError
    from ..hub import HubError
    from ..state.gitrun import GitError
    from . import hubgate

    try:
        head = hubgate.hub_head(root)
    except (HubError, ConfigError, GitError) as exc:
        # the hub head cannot be read (ORCH-606): the joined answer carries
        # the fault as its own line, every member's result kept, no evidence
        # record and no relay at a head nobody read
        joined = hubgate.joined_head_fault(hubgate.joined(results, ""), exc)
        joined["gate"] = "ingest"
        joined["subject"] = "ingest"
        return joined
    joined = hubgate.joined(results, head)
    joined["gate"] = "ingest"
    joined["subject"] = "ingest"
    if joined.get("state") == "pending":
        # a member whose baseline job still runs: its answer, retry
        # included, is the run's answer — no evidence named and no relay
        # written for a measurement that has not happened (the widening's
        # WR-hub-gates-C1-3)
        return joined
    joined["evidence"] = record_path(root, "ingest", "ingest", head)
    joined["metrics"].update(_coverage_keys(root, results))
    from ..state.store import StoreRefused as _refused_of

    try:
        _relay(root, head, bool(joined["passed"]))
    except _refused_of as exc:
        # a refused relay record is no pass: the step-results rule would
        # refuse the result behind the gate's back (the review's finding 15)
        return not_attempted("ingest", "ingest",
                             f"the relay record was refused: {exc.code}", sha=head)
    return joined


def _coverage_keys(root, results: list) -> dict:
    """The coverage keys of the joined answer (the widening's WR-hub-gates-4):
    the strictest share, and every uncited file under its member-path prefix."""
    from . import hubgate

    share = None
    uncited: list[str] = []
    total = 0
    for one in results:
        metrics = one.get("metrics") or {}
        if "share" not in metrics:
            continue
        value = float(metrics["share"])
        share = value if share is None else min(share, value)
        prefix = hubgate.member_prefix(root, str(one.get("repo", "")))
        uncited.extend(f"{prefix}{name}" for name in (metrics.get("uncited") or []))
        total += int(metrics.get("uncited_total", 0) or 0)
    if share is None:
        return {}
    uncited.sort()
    return {"share": share, "threshold": COVERAGE_MIN,
            "uncited": uncited[:200], "uncited_total": total}


def _sites(root, config, repo: str, repository: str = "") -> list:
    """The sites the run measures (the plan's 3.1): in a single project the
    project's own; at a hub the named member, else the run's repository —
    the refusal's own remedy, typed (the widening's WR-hub-gates-4) — else
    one run over every member, the ``[[repo]]`` entries in file order, for a
    baseline precedes the first cycle and names no story."""
    from ..hub import HubError, is_hub, names
    from ..state import hub as SH
    from . import hubgate

    if not is_hub(config):
        if repo:
            # a caller-caused fault: carried for the exit mapping, exit 2
            # (the widening's WR-hub-gates-12) — never a bare Refused, which
            # answered exit 1 outside the one mapping
            raise HubError("not_hub", f"--repo {repo}: this project is not a hub")
        return [SH.site(root, "")]
    if repo:
        return [SH.site(root, repo)]
    if repository:
        return [SH.site(root, repository)]
    members = list(names(config))
    if not members:
        # at a hub every refusal of the site resolution is a HubError, so
        # the command's one exit mapping holds it (the widening's
        # WR-hub-gates-12; the round's widen-hub-gates-r1-C2-1): a bare
        # Refused here answered exit 1 outside the mapping
        raise HubError("repo_needed", hubgate.repo_refusal("gate ingest", root))
    return [SH.site(root, name) for name in members]


def _measure_one(root, run: str, site, *, wait, retry, session_id) -> dict:
    """One site's measurement (D3): the single-project ingest given the
    site — at a member, the coverage counts the member's tree and the head
    is the member's integration branch's tip, read in the member."""
    if site.name:
        from ..state.gitrun import GitError
        from . import hubgate

        try:
            head = hubgate.member_head(site)
        except GitError as exc:
            raise Refused(
                f"no local integration branch {site.branch!r} of {site.name} to "
                f"measure: {exc}") from exc
        prefix = hubgate.member_prefix(root, site.name)
        cov = coverage(root, head, git_at=site.git, cite_prefix=prefix)
    else:
        head = _integration_head(root, site.config)
        cov = coverage(root, head)
    _texts, unreadable = _analysis_texts(root)
    passed = not unreadable and cov["share"] >= COVERAGE_MIN
    failures: list[str] = []
    if not passed:
        failures = ([f"an analysis file cannot be read: {unreadable[0]}"] if unreadable
                    else [_share_failure(cov)])
    outcome = _baseline_attach(root, run, head, wait=wait, retry=retry,
                               session_id=session_id, repo=site.name)
    if outcome.pending:
        return dict(outcome.output)  # the pending object alone
    taken, error = _baseline_answer(head, outcome.output)
    if error:
        return not_attempted("ingest", "ingest", error, sha=head)
    metrics = {
        **cov,
        "baseline": taken,
    }
    from ..state.store import StoreRefused as _refused_of

    try:
        _relay(root, head, passed)
    except _refused_of as exc:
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


def coverage(root, head: str, git_at=None, cite_prefix: str = "") -> dict:
    """The cited share of the source files at ``head`` (D9): total, the files
    of ``git ls-tree -r -z --name-only <head>`` in class ``source``; cited,
    those a citation names in a ``*.md`` directly under :data:`ANALYSIS_DIR`.
    ``uncited`` is cut to 200 names, ``uncited_total`` is the whole count."""

    listed = _source_files(root, head, git_at=git_at)
    matchable = set(listed)
    if cite_prefix:
        # the widening's <member path>/<file> citation form (3.3): a
        # citation of the member's path under the project root names the
        # member's file too
        matchable |= {f"{cite_prefix}{one}" for one in listed}
    cited_raw = citations(root, matchable)
    cited = {
        one[len(cite_prefix):] if cite_prefix and one.startswith(cite_prefix) else one
        for one in cited_raw
    }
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


def _source_files(root, head: str, git_at=None) -> list[str]:
    """Every path of the commit in class ``source``, exactly as ``git
    ls-tree -z`` prints it (a path may hold spaces and non-ASCII); the git
    runs at ``git_at`` — a member's own repository — while the classes are
    the project's (the widening's hub-gates)."""
    from .. import project as project_mod
    from ..state.store import git

    raw = git(git_at if git_at is not None else root, "ls-tree", "-r", "-z",
              "--name-only", head)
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


def _baseline_attach(root, run: str, head: str, *, wait, retry, session_id,
                     repo: str = ""):
    """Attach to the ``baseline take`` job keyed by the head (3.4); at a
    member, ``repo`` names it and the record is D4's ``ingest.<repo>``."""
    from . import jobs

    job = jobs.JobSpec(
        command="baseline take",
        subject="ingest",
        commit=head,
        work="vsdd.gates.baseline:take_work",
        args={"name": "ingest", "commit": head, "repo": repo},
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

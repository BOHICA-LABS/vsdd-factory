"""The gates at a hub (plan widen/wave-4/hub-gates.md 3.1, packages G1, G2).

One home of the per-member join: :func:`sites` resolves the sites a gate
measures — the named member, the run's repository, or every member with a
story in the cycle — and :func:`joined` is the one result over their
measurements (D3: a member's measurement is the single-project gate given
the member's view; what joins is this function). :func:`plan_rows` is the
plan gate's H-REPO row, and :func:`repo_refusal` the ``repo_needed`` text
the gates answer (wave-5 ORDER.md 9.5, M3's form).

Nothing here writes: a member's measurement makes the single-project
gate's own writes, under the names of ``VH.unit_subject`` (5.2).
"""

from __future__ import annotations

from pathlib import Path

__all__: list[str] = []

_NO_REPO = "repo_needed"


def _root(project) -> Path:
    from ..state.store import root_of

    return Path(root_of(project))


def _config(root: Path):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


def sites(root, run, *, repo: str = "", every: bool = False, config=None) -> list:
    """The sites a gate measures, in measure order (3.1): the named member;
    else the run's ``repository``; else, with ``every``, every member with a
    story in the run's cycle, in ``[[repo]]`` file order; else
    ``HubError("repo_needed")``. ``--repo`` in a single project and ``--repo``
    of no entry are ``HubError`` from :func:`vsdd.state.hub.site` itself
    (M1, M6); a member not cloned is ``member_missing`` (M4). ``config``, the
    configuration the caller read first (the widening's WR-hub-gates-7),
    saves the reload whose ``ConfigError`` would bury the base's refusal.

    The site's ``root`` is the hub's root and its ``git`` the member's
    directory; ``config`` is the member's view, whose ``layout`` reads
    ``single`` (D3)."""
    from ..hub import HubError, is_hub
    from ..state import hub as SH
    from ..state.runs import run_require

    root = _root(root)
    if not is_hub(config if config is not None else _config(root)):
        if repo:
            return [SH.site(root, repo, config=config)]
        return [SH.site(root, "", config=config)]
    if repo:
        return [SH.site(root, repo, config=config)]
    record = run_require(root, run)
    name = str(record.get("repository", "") or "")
    if name:
        return [SH.site(root, name, config=config)]
    if every:
        members = members_of_cycle(root, str(record.get("cycle", "") or ""))
        if members:
            return [SH.site(root, one, config=config) for one in members]
    raise HubError(_NO_REPO, repo_refusal("the gate", root))



def site_or_refusal(root, run: str, repo: str, command: str, config=None):
    """The gate's site and its refusal, one home (the widening's
    WR-hub-gates-18, where ``gate_wave._site_of`` and ``gate_sweep._site_of``
    were the same function twice): a pair, the first site of the run or,
    when the hub refuses, ``(message, code)`` — ``command`` named in the
    ``repo_needed`` text, the hub code riding to the command's exit mapping
    through :func:`carry` (the widening's WR-hub-gates-12). The subject of
    the not-attempted answer stays each gate's own: the wave gate's names a
    subject, the sweep's does not."""
    from ..hub import HubError

    try:
        return sites(root, run, repo=repo, config=config)[0], None
    except HubError as exc:
        message = repo_refusal(command, root) if exc.code == "repo_needed" else exc.message
        return None, (message, exc.code)


def members_of_cycle(root, cycle: str) -> list:
    """The members with a story in ``cycle``, in ``[[repo]]`` file order:
    each story's ``repo`` frontmatter, validated — a story naming a member
    that is no entry is ``HubError("unknown_repo")``. A story of no member
    (frontmatter without ``repo``) holds no member here."""
    from ..hub import is_hub, member_entry, names
    from ..gates.planlib import stories_of

    root = _root(root)
    config = _config(root)
    if not is_hub(config):
        return []
    known = names(config)
    found: list[str] = []
    for story in stories_of(root, cycle):
        repo = str((story.get("meta") or {}).get("repo", "") or "")
        if not repo:
            continue
        if member_entry(config, repo) is None:
            from ..hub import HubError

            raise HubError("unknown_repo", f"the story's repo {repo} is no [[repo]] entry")
        if repo in known and repo not in found:
            found.append(repo)
    return found


def hub_head(root) -> str:
    """The hub head over EVERY ``[[repo]]`` member (the `head` of the gates'
    hub path, the `sha` of the joined answer and the `head` a caller gives
    ``GR.standing``): the members' string — :func:`vsdd.state.hub.head_of`
    over :func:`vsdd.state.hub.hub_heads` (ORCH-458: one reading, the
    members' integration branch heads, a checkout's ``HEAD`` never read) —
    the one string a hub-level survey holds as its ``head``. In a single
    project the hub-level site's own head, which is the head of the
    project."""
    from ..hub import is_hub
    from ..state import hub as SH

    root = _root(root)
    config = _config(root)
    if not is_hub(config):
        return SH.head([SH.site(root, "")])
    return SH.head_of(SH.hub_heads(root, config))


class _Joined(dict):
    """The joined answer with the members' uncut lines riding beside its
    entries (the narrow third pass of co-final-product-503): a ``dict``
    subclass, so ``json.dumps`` of the answer, ``dict()`` of it, a walk over
    its keys and the commands' print see the joined keys alone — the lines
    the head fault's dress needs are never an entry of the answer.
    :func:`joined_head_fault` reads them here."""

    members_lines: list


def joined(results: list, head: str) -> dict:
    """The one result over every member (3.1): ``passed`` when all are,
    ``sha`` ``SH.head``, ``metrics.repos``, every failure line prefixed
    ``<repo>: ``. Each element of ``results`` is one member's gate result
    with the member's name under ``"repo"``. A member whose job still runs
    — a ``pending`` answer — is the answer whole, with its retry remedy:
    the join never folds a pending member into a finished one (the
    widening's WR-hub-gates-C1-3). A member's ``error`` that its
    ``failures`` already carry — whole, or as the member's own cut of it —
    is not repeated (the widening's WR-hub-gates-4); when the join is not
    ok, ``error`` names the first failing member (the widening's
    WR-hub-gates-20). None of the keys a joined release answer owes
    ``verify.js`` (WV-7: ``required``, ``needs``, ``holdout``,
    ``holdout_batches``, ``base``, ``diff_patch``) stands here: those are
    ``hub-run``'s to add (the plan's 1.3). The joined lines stand under the
    gates' one cap, applied once (:func:`_one_cap`, ORCH-2570): where the
    whole list holds the schema it is the join's list byte for byte, a
    long line is cut behind the member's name, and a list of more than 20
    lines has every failing member's first line first and is cut once —
    so every failing member is named while at most 19 fail, 18 under a
    head fault, where the fault's line takes one of the places. The joined
    ``error`` — the schema binds no length there — is the first joined
    line whole. The members' uncut lines ride on the answer object, beside
    its entries, for :func:`joined_head_fault` — never an entry of the
    answer: the commands print the joined keys alone."""
    from . import gatelib

    for one in results:
        if one.get("state") == "pending":
            return dict(one)  # the pending member's answer, retry included
    rows: list[dict] = []
    failures: list[str] = []
    wholes: list[str] = []
    oks: list[bool] = []
    members_lines: list[list[str]] = []
    for one in results:
        name = str(one.get("repo", "") or "")
        ok = one.get("ok", True) is not False
        oks.append(ok)
        rows.append({
            "repo": name,
            "passed": one.get("passed") is True,
            "sha": str(one.get("sha", "") or ""),
            "failures": len(one.get("failures") or []),
        })
        error = str(one.get("error", "") or "")
        own = [str(line) for line in (one.get("failures") or [])]
        lines = [f"{name}: {line}" for line in own]
        # a refused member's `error` is one more line only where the
        # member's own lines hold neither it nor its first 400 characters:
        # the member's answer cuts its lines and keeps the error whole, so
        # the whole error and its cut are one line here, never two
        if (not ok and error and error not in own
                and error[:gatelib.FAILURE_LENGTH] not in own):
            lines.append(f"{name}: {error}")
        failures.extend(lines)
        members_lines.append(lines)
        if lines:
            first = own[0] if own else ""
            cut = error[:gatelib.FAILURE_LENGTH]
            # the joined `error` is the first joined line whole: the
            # member's `error` where its first line is that error's own
            # cut, else the first line as the member's answer holds it —
            # a member that is ok and one that is not alike
            carries = not own or first == cut
            whole = error if error and carries else first
            wholes.append(f"{name}: {whole}")
    answer = _Joined({
        "ok": all(oks) if oks else False,
        "passed": all(one["passed"] for one in rows) if rows else False,
        "sha": str(head),
        "state": "joined",
        "error": wholes[0] if wholes else "",
        "failures": _one_cap(members_lines),
        "metrics": {"repos": rows},
    })
    answer.members_lines = members_lines
    return answer


def _one_cap(members_lines: list, fault: str = "") -> list:
    """The joined failure list under the gates' one cap, applied once
    (ORCH-2570): where the whole list holds the gate result's schema (20
    lines of 400 characters) it is the join's list byte for byte, the head
    fault's line last where one rides; a list of at most 20 lines with a
    long line keeps the order, every line cut at 400 characters; a list of
    more than 20 lines has the head fault's line first, then every failing
    member's first line, then the members' other lines in the join's
    order, and :func:`gates.gatelib.capped_failures` cuts the list once —
    19 lines and one ``and <n> more`` — so every failing member is named
    while at most 19 fail, 18 under a head fault, where the fault's line
    takes one of the places. The cap's numbers are gatelib's own and move
    not."""
    from . import gatelib

    whole = [line for lines in members_lines for line in lines]
    if fault:
        whole.append(fault)
    if len(whole) > gatelib.FAILURES_MAX:
        lead = [fault] if fault else []
        firsts = [lines[0] for lines in members_lines if lines]
        rest = [line for lines in members_lines for line in lines[1:]]
        return gatelib.capped_failures([*lead, *firsts, *rest])
    if all(len(line) <= gatelib.FAILURE_LENGTH for line in whole):
        return whole
    return [line[:gatelib.FAILURE_LENGTH] for line in whole]


def joined_head_fault(joined: dict, fault: Exception) -> dict:
    """The joined answer dressed when the hub head cannot be read
    (ORCH-606): every member's result kept, the fault's text — it names the
    member — one line of the whole list under the same one cap
    (:func:`_one_cap`: last where the list holds the schema, cut with the
    others when one is long, first when the count is cut), ``passed`` false
    (the gate never lands wider), ``sha`` empty; at a head nobody read no
    evidence record stands. ``joined`` is the join the caller made over the
    members' results at ``""``."""
    text = str(fault)
    members_lines = getattr(joined, "members_lines", None)
    joined["ok"] = False
    joined["passed"] = False
    joined["error"] = text
    if members_lines is None:
        # a pending member's answer dressed under a head fault: the command
        # does not check a pending answer, and its dress is the base's
        joined["failures"] = [*(joined.get("failures") or ()), text]
    else:
        joined["failures"] = _one_cap(members_lines, text)
    joined["evidence"] = ""
    return joined


def joined_release(sites: list, results: list, head: str) -> dict:
    """The joined release answer (WV-7, RESOLUTIONS-hub.md P5): the joined
    answer without ``metrics.repos``, and with ``metrics.required`` (the
    union in the first member's order), ``metrics.needs`` (true where a
    member's is), ``metrics.holdout_batches`` and ``metrics.holdout`` (the
    first member's that has a batch), ``metrics.base`` (SHA-1 of the sorted
    ``<name> <base>`` lines) and ``diff_patch`` — one text of each
    member's diff, read through
    :func:`gates.diffpatch.read_patch` with the member's two prefixes (the
    ``--src-prefix=a/<name>/`` and ``--dst-prefix=b/<name>/`` in every argv
    form it hands git) and made text by the writers' one rule
    :func:`gates.diffpatch.patch_text`, ``""`` when one cannot be made.
    Every finding's
    ``location.path`` gains ``<name>/`` and its key the same in its path
    field: ``<category>:<name>/<path>:<clause>``. ``results[i]`` is
    ``sites[i]``'s measurement."""
    import hashlib

    answer = joined(results, head)
    if answer.get("state") == "pending":
        # a member whose measurement still runs: its answer is the join
        # whole, retry included (the widening's WR-hub-gates-C1-3)
        return answer
    metrics = answer["metrics"]
    metrics.pop("repos", None)
    required: list[str] = []
    needs: dict = {}
    findings: list[dict] = []
    bases: list[str] = []
    diffs: list[str] = []
    holdout: dict = {}
    batches: list = []
    for site, one in zip(sites, results):
        name = str(one.get("repo", "") or getattr(site, "name", ""))
        own_metrics = dict(one.get("metrics") or {})
        for key in (own_metrics.get("required") or ()):
            if key not in required:
                required.append(str(key))
        for key, value in (own_metrics.get("needs") or {}).items():
            needs[key] = bool(needs.get(key)) or bool(value)
        if not batches and (own_metrics.get("holdout_batches") or ()):
            batches = list(own_metrics.get("holdout_batches") or ())
            holdout = dict(own_metrics.get("holdout") or {})
        bases.append(f"{name} {str(one.get('base', '') or '')}")
        for made in one.get("findings") or ():
            findings.append(_member_finding(made, name))
    # the diffs last, so one member's unreadable diff costs the patch, never
    # the union of the members' metrics
    for site, one in zip(sites, results):
        name = str(one.get("repo", "") or getattr(site, "name", ""))
        text = _member_diff(site, one, name)
        if text is None:
            diffs = []
            break
        diffs.append(text)
    metrics["required"] = required
    metrics["needs"] = needs
    metrics["holdout_batches"] = batches
    metrics["holdout"] = holdout
    metrics["base"] = hashlib.sha1(
        "\n".join(sorted(bases)).encode("utf-8")).hexdigest()
    answer["findings"] = findings
    answer["diff_patch"] = "".join(diffs) if results else ""
    return answer


def _member_finding(made: dict, name: str) -> dict:
    """One member's finding with ``<name>/`` before its path (P5): in the
    location and in the key's path field."""
    out = dict(made)
    where = dict(made.get("location") or {})
    path = str(where.get("path", "") or "")
    where["path"] = f"{name}/{path}" if path else path
    out["location"] = where
    key = str(made.get("key", "") or "")
    head, sep, rest = key.partition(":")
    if sep:
        out["key"] = f"{head}:{name}/{rest}"
    return out


def _member_diff(site, one: dict, name: str) -> str | None:
    """The member's diff with the member's prefixes (P5), run in its
    directory; ``None`` when it cannot be made. Read through
    :func:`gates.diffpatch.read_patch` — the two prefixes in every argv
    form, git's own words and the ``--text --no-textconv`` words — so no
    attribute of the member's tree blinds the release review's patch
    (ORCH-1679): a member's text file an attribute calls binary shows its
    lines, no textconv view stands in the joined patch, and a NUL file
    keeps git's one ``Binary files`` line. The writers' text rule
    (:func:`gates.diffpatch.patch_text`) turns the bytes into the patch
    text; a git fault answers ``None``, and so does a reading whose two
    halves disagree — :func:`gates.diffpatch.read_patch` raises
    :exc:`ValueError` there, and the hub's own rule is that one member's
    unreadable diff costs the patch, never the union of the metrics."""
    from ..state import gitrun
    from .diffpatch import patch_text, read_patch

    base = str(one.get("base", "") or "")
    sha = str(one.get("sha", "") or "")
    if not base or not sha:
        return None
    src = f"--src-prefix=a/{name}/"
    dst = f"--dst-prefix=b/{name}/"
    try:
        raw = read_patch(
            site.git,
            ("diff", "--no-color", "--no-ext-diff", src, dst, base, sha),
            ("diff", "--no-color", "--no-ext-diff", "--text", "--no-textconv",
             src, dst, base, sha))
    except (gitrun.GitError, ValueError):
        return None
    return patch_text(raw).decode("utf-8", "surrogateescape")


def repo_refusal(command: str, root) -> str:
    """The ``repo_needed`` text of a gate (M3's form, wave-5 ORDER.md 9.5):
    it names the command that was run and the members."""
    from ..hub import names

    members = ", ".join(names(_config(_root(root))))
    return f"{command} at a hub needs --repo <name> (members: {members})"


def plan_rows(ctx) -> list[dict]:
    """The plan gate's H-REPO row (3.2), last in :data:`gate_plan.PLAN_CHECKS`:
    at a hub each story of the cycle names an entry and, on a fast route
    with a ``cross_repo`` delta, one of the delta's members. Nothing in a
    single project."""
    from ..hub import is_hub, member_entry

    root = ctx["root"]
    config = ctx.get("config") or _config(_root(root))
    if not is_hub(config):
        return []
    from ..gates.planlib import finding

    owner = _owner()
    findings: list[dict] = []
    fast = str(ctx.get("route", "")) in ("trivial", "bugfix", "hotfix")
    cross = [str(one) for one in (ctx.get("cross_repo") or [])]
    story = ctx.get("story")
    stories = [story] if story else (ctx.get("cycle_stories")
                                     or ctx.get("stories") or [])
    for story in stories:
        meta = story.get("meta") or {}
        repo = str(meta.get("repo", "") or "")
        if not repo:
            findings.append(finding(
                story.get("rel", ""), "H-REPO:no_member",
                f"{story['id']} names no member: set repo = "
                f"{' | '.join(str(one) for one in member_list(ctx))} in its frontmatter",
                owner, category="traceability"))
            continue
        if member_entry(config, repo) is None:
            findings.append(finding(
                story.get("rel", ""), "H-REPO:no_entry",
                f"{story['id']}'s repo {repo} is no [[repo]] entry", owner,
                category="traceability"))
            continue
        if fast and cross and repo not in cross:
            findings.append(finding(
                story.get("rel", ""), "H-REPO:outside_delta",
                f"{story['id']} touches {repo}, and the delta's cross-repo change "
                f"names {', '.join(cross)}", owner, category="traceability"))
    return findings


def member_list(ctx) -> list:
    from ..hub import names

    return list(names(_config(_root(ctx["root"]))))


# ---------------------------------------------------------------------------
# The exit codes of the hub refusals (the widening's WR-hub-gates-12): one
# home, mapped from the HubError code the gates carry on their not-attempted
# results under the private ``_hub`` key.

#: The codes 5.1 answers with exit 2 — what a caller causes.
EXIT_TWO = frozenset({"not_hub", "bad_name", "unknown_repo", "repo_needed"})

#: The codes 5.1 answers with exit 1 — a member's own state, not the
#: caller's fault and never a usage error.
EXIT_ONE = frozenset({"member_missing", "not_a_repository"})


def carry(result: dict, code: str) -> dict:
    """Record a hub refusal's code on a not-attempted result; the command
    reads it through :func:`exit_code` and strips it with :func:`strip`
    before its schema check."""
    result["_hub"] = code
    return result


def exit_code(result: dict) -> int | None:
    """The exit code 5.1 gives the carried code: 2 for a caller-caused hub
    refusal, 1 for a member's own state, ``None`` for anything else."""
    code = result.get("_hub")
    if code in EXIT_TWO:
        return 2
    if code in EXIT_ONE:
        return 1
    return None


def strip(result: dict) -> dict:
    """Take the private ``_hub`` key off again."""
    result.pop("_hub", None)
    return result


# ---------------------------------------------------------------------------
# The git reads a member's part needs, raising (the widening's
# WR-hub-gates-18): the caller answers a GitError as a refusal, and no broad
# except turns a git fault into a measured answer.


def member_head(site) -> str:
    """The tip of the site's integration branch, read in the member's own
    repository (F2: a member's commit is an invalid reference in the hub's
    own). The reference is the branch's own ref, verified — a bare name
    resolves a tag of the same name first (the widening's WR-hub-gates-C2-3).
    ``GitError`` rises to the caller."""
    from ..state import gitrun

    return gitrun.git(site.git, "rev-parse", "--verify",
                      f"refs/heads/{site.branch}^{{commit}}").strip()


def is_ancestor(git_at, a: str, b: str) -> bool:
    """Whether ``a`` is an ancestor of ``b``, read in the repository the
    commits belong to. Exit 1 is git's answer "not an ancestor"; every other
    ``GitError`` rises to the caller, answered as a refusal there (the
    widening's WR-hub-gates-18)."""
    from ..state import gitrun

    try:
        gitrun.git(git_at, "merge-base", "--is-ancestor", a, b)
    except gitrun.GitError as exc:
        if exc.returncode == 1:
            return False
        raise
    return True


def git_root(root, repo: str, path):
    """The repository a worktree at ``path`` is registered with — the
    member's own when ``repo`` names one (F2). The public reader of
    :func:`vsdd.state.worktrees._git_root`, here because no unit edits
    another's state file."""
    from ..state.worktrees import _git_root

    return _git_root(root, repo, path)


def member_prefix(root, name: str) -> str:
    """The member's directory under the project root, with the slash — the
    prefix of the ``<member path>/<file>`` citation form (3.3). Empty at the
    hub level or for an unknown member. The prefix is computed against the
    resolved root, so a root spelled through a symbolic link answers the
    member's real relative path and not the ValueError's words
    (co-final-product-63-r4-O1)."""
    from ..hub import is_hub, member_dir, member_entry

    base = _root(root).resolve()
    hub_config = _config(base)
    if not is_hub(hub_config):
        return ""
    entry = member_entry(hub_config, name)
    if entry is None:
        return ""
    return f"{member_dir(base, entry).relative_to(base)}/"


def _owner() -> str:
    from ..gates import planlib as PL

    return PL.owner_of("stories")

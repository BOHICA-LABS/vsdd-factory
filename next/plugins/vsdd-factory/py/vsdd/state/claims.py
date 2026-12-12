"""The work-claim store (records/work-claim.md; plan widen/wave-4/
team-claims.md 3.1, 3.2).

A claim is one tracked file on the state branch,
``cycles/<cycle>/claims/<scope>.json``: it is how two clones see who holds
a piece of work. The one way a claim is taken or changed is :func:`take`
(T-PUBLISH): every caller syncs first, the claim files are built on the
remote's head in one commit that changes nothing else, and the push is
leased to that head. A claim the remote has not accepted is held by
nobody. Reading never raises: a file that does not parse, fails its
schema or is misnamed is a claim held by somebody else (5.4 (1)).

``state_of`` answers ``none`` (team use off), ``here``, ``elsewhere`` or
``free``; ``guard`` is the store's write-path half of T-CLAIM, and
``admit_claim`` the admission's. The scopes and what each covers are the
typed view of spec ``tables/work-claim-scopes.toml`` — that table is the
one definition, held here by a test (D1). Killing a take is safe by 5.2:
the next take's sync finds the claim, and a full sync removes what no run
holds (T-RELEASE, ``claims_sync``).
"""

from __future__ import annotations

import json
import re
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .gitrun import GitError, git as run_git
from .store import StoreCorrupt, StoreRefused, root_of, safe_segment

__all__: list[str] = []

#: The byte cap of one claim file (records/work-claim.md).
CLAIM_CAP = 1_000

#: Standing cycle of the scopes that name no product cycle.
STANDING = "_standing"

#: One take's whole budget, its syncs included, shared by a process (D6,
#: T-FRESH).
TAKE_BUDGET = 30.0

#: The next step a spent take budget's refusal names (ORCH-824), measured
#: on 2026-12-06: the deadline is the process's, so the take can be run
#: again; a push is accepted only whole, so nothing was claimed or pushed
#: half, and the retried take's own first sync brings in any claim commit
#: the spent take pushed.
SPENT_BUDGET_REMEDY = (
    "run the command again: it syncs first, and any claim the spent take "
    "pushed arrives whole with that sync")

#: The words a lost claim-take race carries (ORCH-2044): the push of the
#: claim commit met a race another clone won and answered no words of its
#: own — the push's verdict ``lost_race``, the state branch on the remote
#: moved while the claim was pushed. Raised for that verdict alone; the
#: verdict ``missing`` (the state branch gone from the remote) has a
#: sentence of its own. The refusal never falls back to the bare code:
#: the sentence names the lost race and a way on, and
#: :mod:`...surveys.feature`'s begin step reads the mark to answer the
#: queuing stop of the race it is (T-PUBLISH's "a lost race: the caller
#: syncs again and reads the claims that arrived" is the claim store's
#: own way on — the marking takes no second sync). Held by
#: tests/unit/test_co_final_product_417_round.py::
#: test_a_lost_claim_take_names_the_race_and_a_way_on and
#: test_a_lost_race_names_what_the_push_met.
TAKE_LOST = "the claim take lost its race"

#: The commit message of the one commit a claim changes (T-PUBLISH).
COMMIT_TITLE = "factory: work claims"


class ClaimError(Exception):
    """A claim request that is not one (``bad_scope``)."""


# ------------------------------------------------------------ the scopes ---


@dataclass(frozen=True)
class Scope:
    """One row of spec ``tables/work-claim-scopes.toml``, typed (D1).

    ``held`` is the row's ``held`` (``unit``, ``run`` or ``act``).
    """

    id: str
    file: str
    workflows: tuple[str, ...]
    held: str
    covers_paths: tuple[str, ...] = ()
    not_paths: tuple[str, ...] = ()
    covers_new: tuple[str, ...] = ()
    not_new: tuple[str, ...] = ()
    covers_branch: str = ""
    cycle_kinds: tuple[str, ...] = ()
    why: str = ""

    def rel(self, cycle: str) -> str:
        """The claim file's path relative to ``.factory/``."""
        return self.file.replace("<cycle>", cycle)


def _compile(glob: str) -> re.Pattern:
    """One glob of a covers field to a compiled pattern (D1): ``*`` stays
    inside one segment, ``**`` crosses them, ``<cycle>`` and ``<id>`` are
    named groups. A ``*`` that stands directly before ``.<id>`` names a
    decision's kind (state/decisions.py: the record's ident is the kind,
    or the kind, a dot and the subject) and compiles to one run without a
    dot and without a slash, so ``<id>`` takes the whole dotted story id.
    ``<sid>`` is a story id (``S-<epic>.<nn>``), compiled here as the
    literal ``S-[0-9]+\\.[0-9]{2}``: a second writing that agrees with
    the ``[story]`` row's ``id`` of py/vsdd/policy/artifacts.toml —
    that row stays the single definition, and a tie test in
    tests/unit/test_co_final_product_39_round.py reads the row through
    the policy loader and holds the two to the same sample ids.
    ``<n>`` is the writer's counter, digits alone: together they are
    the story scope's evaluation cover, which asks the writer's whole
    form ``story.<id>-<n>.json`` and nothing shorter (ORCH-800)."""
    out: list[str] = []
    index = 0
    while index < len(glob):
        if glob.startswith("**", index):
            # ORCH-966: a path may carry a line feed, so the run the `**`
            # spells matches every character (the inline DOTALL flag); the
            # pattern ends in `\Z`, which keeps the whole path to the end
            # of its text ($ would also match before a line feed that
            # ends it).
            out.append("(?s:.*)")
            index += 2
            continue
        char = glob[index]
        if char == "*":
            out.append("[^./]*" if glob.startswith("*.<id>", index)
                       else "[^/]*")
        elif glob.startswith("<sid>", index):
            out.append("(?P<id>S-[0-9]+\\.[0-9]{2})")
            index += len("<sid>")
            continue
        elif glob.startswith("<n>", index):
            out.append("(?P<n>[0-9]+)")
            index += len("<n>")
            continue
        elif char == "<":
            end = glob.find(">", index)
            out.append(f"(?P<{glob[index + 1:end]}>[^/]+)")
            index = end + 1
            continue
        else:
            out.append(re.escape(char))
        index += 1
    return re.compile("".join(out) + r"\Z")


@dataclass(frozen=True)
class _Matcher:
    """The compiled ``covers`` of one scope: patterns and the negations."""

    patterns: tuple
    not_patterns: tuple = ()

    def covers(self, relative: str) -> bool:
        return self.cover_cycle(relative, "") is not None

    def cover_cycle(self, relative: str, default: str):
        """The cycle the covering match names — the pattern's ``<cycle>``
        group when it has one, else ``default`` — or ``None`` when no
        pattern covers ``relative``. A ``not_paths``/``not_new`` hit
        answers ``None``: the negations are taken out of the covers."""
        for neg in self.not_patterns:
            if neg.fullmatch(relative):
                return None
        for pattern in self.patterns:
            found = pattern.fullmatch(relative)
            if found is not None:
                named = found.groupdict().get("cycle")
                return str(named) if named else default
        return None


def _typed(id: str, file: str, row: dict) -> Scope:
    return Scope(
        id=id,
        file=file,
        workflows=tuple(str(w) for w in (row.get("workflows") or ())),
        held=str(row.get("held", "")),
        covers_paths=tuple(row.get("covers_paths") or ()),
        not_paths=tuple(row.get("not_paths") or ()),
        covers_new=tuple(row.get("covers_new") or ()),
        not_new=tuple(row.get("not_new") or ()),
        covers_branch=str(row.get("covers_branch", "")),
        cycle_kinds=tuple(row.get("cycle_kinds") or ()),
        why=str(row.get("why", "")),
    )


#: The typed view of the spec's table (D1). The story row's ``<id>`` is
#: bound by :func:`parse_scope`; the table row stays the template.
SCOPE_IDS = ("story.<id>", "cycle", "spec", "open", "open.hotfix")

_TEMPLATES: dict[str, Scope] = {
    "story.<id>": _typed(
        "story.<id>", "cycles/<cycle>/claims/story.<id>.json",
        {
            "workflows": ("story", "wave", "feature", "verify", "maintain", "multi"),
            "held": "unit",
            "covers_paths": (
                "cycles/<cycle>/units/story.<id>.json",
                "cycles/<cycle>/red/<id>.json",
                "demo/<cycle>/<id>/**",
                # the writer's whole form (ORCH-800): <n> digits alone and
                # <sid> a story id, so an evaluation file of the folder
                # named otherwise falls under the cycle's claim with the
                # folder's other files, not under a story S's
                "holdout/evaluations/<cycle>/story.<sid>-<n>.json",
            ),
            "covers_new": ("cycles/<cycle>/decisions/*.<id>.json",
                           "cycles/<cycle>/decisions/*.<id>.md"),
            "covers_branch": "story/<id>",
        },
    ),
    "cycle": _typed(
        "cycle", "cycles/<cycle>/claims/cycle.json",
        {
            "workflows": ("spec", "plan", "feature", "wave", "verify", "release",
                          "multi", "ingest", "maintain"),
            "held": "run",
            "covers_paths": (
                "cycles/<cycle>/cycle.json",
                "cycles/<cycle>/units/*.json",
                "holdout/evaluations/<cycle>/*.json",
            ),
            "not_paths": (
                "cycles/<cycle>/units/story.*.json",
                "cycles/<cycle>/units/spike*.json",
                "cycles/<cycle>/units/discover*.json",
                # the writer's whole form (ORCH-800): a story-named
                # evaluation that is not story.<id>-<n>.json is this
                # scope's to cover beside the folder's other files
                "holdout/evaluations/<cycle>/story.<sid>-<n>.json",
            ),
            "covers_new": ("cycles/<cycle>/decisions/*.json",
                           "cycles/<cycle>/decisions/*.md"),
            "not_new": ("cycles/<cycle>/decisions/*.S-*",
                        "cycles/<cycle>/decisions/brief*",
                        "cycles/<cycle>/decisions/ideas*"),
        },
    ),
    "spec": _typed(
        "spec", "cycles/_standing/claims/spec.json",
        {
            "workflows": ("spec", "feature", "ingest"),
            "held": "run",
            "covers_paths": ("specs/**", "holdout/*.md"),
            "not_paths": ("specs/product/brief.md",),
        },
    ),
    "open": _typed(
        "open", "cycles/_standing/claims/open.json",
        {
            "workflows": (),
            "held": "act",
            "covers_new": ("cycles/*/cycle.json",),
            "cycle_kinds": ("product", "feature", "maintenance"),
        },
    ),
    "open.hotfix": _typed(
        "open.hotfix", "cycles/_standing/claims/open.hotfix.json",
        {
            "workflows": (),
            "held": "act",
            "covers_new": ("cycles/*/cycle.json",),
            "cycle_kinds": ("hotfix",),
        },
    ),
}

#: The story row's workflows but ``story``: the frames whose survey runs
#: the batch arithmetic of 3.3.
BATCH_WORKFLOWS: tuple[str, ...] = tuple(
    w for w in _TEMPLATES["story.<id>"].workflows if w != "story"
)

#: The typed view as the plan promises it (3.1): the scope rows, in the
#: table's own order (D1).
SCOPES: tuple = tuple(_TEMPLATES[_sid] for _sid in SCOPE_IDS)

#: The public name the sync's rows read the templates by (finding
#: WR-team-claims-16: shared helpers carry public names).
TEMPLATES = _TEMPLATES

_MATCHERS: dict[tuple[str, str], _Matcher] = {}
for _sid, _scope in _TEMPLATES.items():
    _MATCHERS[(_sid, "paths")] = _Matcher(
        tuple(_compile(g) for g in _scope.covers_paths),
        tuple(_compile(g) for g in _scope.not_paths),
    )
    _MATCHERS[(_sid, "new")] = _Matcher(
        tuple(_compile(g) for g in _scope.covers_new),
        tuple(_compile(g) for g in _scope.not_new),
    )

_STORY_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*$")
_CLAIM_FILE_RE = re.compile(r"^cycles/([^/]+)/claims/([^/]+)\.json$")
_CYCLE_RE = re.compile(r"^cycles/([^/]+)/")


class _Bound:
    """The ``story.<id>`` scope parsed and bound to one story id."""

    def __init__(self, ident: str, story: str):
        self.template = _TEMPLATES["story.<id>"]
        self.id = ident
        self.story = story

    @property
    def held(self) -> str:
        return self.template.held

    def rel(self, cycle: str) -> str:
        return self.template.rel(cycle).replace("<id>", self.story)


def parse_scope(text: str):
    """The scope named ``text`` — a template id, or ``story.<story>`` with
    the story id's grammar; :class:`ClaimError` (``bad_scope``) otherwise
    (5.1's last row)."""
    text = str(text or "")
    if text in _TEMPLATES:
        return _TEMPLATES[text]
    story = text[len("story."):] if text.startswith("story.") else ""
    if story and _STORY_ID_RE.fullmatch(story) and ".." not in story:
        return _Bound(text, story)
    raise ClaimError("bad_scope")


def _scope_of(scope):
    """The parsed scope of ``scope`` — a :class:`Scope`, a bound one, or
    the id as text."""
    if isinstance(scope, str):
        return parse_scope(scope)
    return scope


def rel(scope, cycle: str) -> str:
    """The claim file of ``scope`` in ``cycle``, relative to ``.factory/``."""
    return _scope_of(scope).rel(cycle)


def is_claim(path: str) -> bool:
    """Whether a state-relative path is a claim file: the folder, the
    ``.json`` suffix and a scope id the typed view knows (5.4 (1))."""
    found = _CLAIM_FILE_RE.match(str(path))
    if not found:
        return False
    stem = found.group(2)
    return stem in _TEMPLATES or bool(story_of(stem))


def story_of(stem: str) -> str:
    """The story id of a ``story.<id>`` stem; ``""`` for a template stem
    or one that names no story."""
    if stem in _TEMPLATES or not stem.startswith("story."):
        return ""
    story = stem[len("story."):]
    return story if _STORY_ID_RE.fullmatch(story) and ".." not in story else ""


# ------------------------------------------------------------- reading -----


def claim_path(root, cycle: str, scope) -> Path:
    """The absolute path of one claim file in the mount."""
    return Path(root_of(root)) / ".factory" / rel(scope, cycle)


def read(root, cycle: str, scope):
    """The claim at ``scope`` in ``cycle``, or ``None`` when absent.

    Never raises for a file's sake: a file that does not parse, fails its
    schema or the cap, or is misnamed answers
    ``{scope, cycle, holder: {}, unreadable: <why>}`` — held by somebody
    else (5.4 (1); plan 3.1)."""
    root = root_of(root)
    scope_id = getattr(_scope_of(scope), "id", str(scope))
    record = _raw_read(claim_path(root, cycle, scope), scope_id, cycle)
    if record is None or record.get("unreadable"):
        return record
    stem = Path(rel(scope, cycle)).stem
    if not _valid_stem(stem, record):
        return _unreadable(scope_id, cycle, "the file's name is not the scope it holds")
    return record


def _raw_read(path: Path, scope_id: str = "", cycle: str = "") -> dict:
    """The parsed record, the ``unreadable`` answer, or ``None``."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:
        return _unreadable(scope_id, cycle, f"the claim file cannot be read: {exc}")
    if len(data) > CLAIM_CAP:
        return _unreadable(scope_id, cycle,
                           f"the claim is {len(data)} bytes; the cap is {CLAIM_CAP}")
    try:
        record = json.loads(data.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        return _unreadable(scope_id, cycle, f"the claim does not parse: {exc}")
    if not isinstance(record, dict):
        return _unreadable(scope_id, cycle, "the claim is not a JSON object")
    problems = _schema_problems(record)
    if problems:
        return _unreadable(scope_id, cycle, f"the claim fails its schema: {problems}")
    return record


def _schema_problems(record) -> str:
    from ..schema import validate
    from .store import registry, schema_of

    problems = validate(record, schema_of("work-claim"), registry())
    return "; ".join(str(problem) for problem in problems[:3])


def _valid_stem(stem: str, record) -> bool:
    scope = str(record.get("scope", ""))
    if stem in _TEMPLATES:
        return scope == stem
    story = story_of(stem)
    return bool(story) and scope == f"story.{story}"


def _unreadable(scope_id: str, cycle: str, why: str) -> dict:
    return {"scope": scope_id, "cycle": cycle, "holder": {}, "unreadable": why}


def claims_all(root) -> list[dict]:
    """Every claim file in the mount, this clone's first (status 3.6 reads
    it through ``status_claims``). Unreadable files stand as they are."""
    root = root_of(root)
    base = Path(root) / ".factory"
    mine = clone_id(root)
    out: list[dict] = []
    if not (base / "cycles").is_dir():
        return out
    for path in sorted((base / "cycles").glob("*/claims/*.json")):
        relative = path.relative_to(base).as_posix()
        cycle = path.relative_to(base).parts[1]
        stem = path.stem
        record = _raw_read(path)
        entry = dict(record) if isinstance(record, dict) and not record.get("unreadable") \
            else _unreadable(stem, cycle, "the claim does not read")
        is_mine = bool(entry.get("holder")) \
            and str(entry["holder"].get("clone", "")) == mine
        out.append({"rel": relative, "cycle": cycle, "mine": is_mine, **entry})
    out.sort(key=lambda entry: (not entry.get("mine"), str(entry.get("rel", ""))))
    return out


# ----------------------------------------------------- this clone's name ---


def clone_id(root) -> str:
    """This clone's record id, ``""`` without a readable record (T-CLAIM
    reads it; 5.1: no record is the sync's refusal, not a claim answer)."""
    from .clone import clone_read
    from .store import StoreCorrupt

    try:
        record = clone_read(root_of(root))
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        return ""
    return str(record.get("id", "")) if record else ""


def team_on(root) -> bool:
    """Whether team use is on in this clone's ``factory.toml`` (the sync's
    :func:`~vsdd.state.sync.team_on` is the one home for a mapping; this
    reads the file)."""
    from ..config import ConfigError, load as load_config
    from .sync import team_on as cfg_team_on

    try:
        config = load_config(Path(root_of(root)) / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError, TypeError):
        return False
    return cfg_team_on(getattr(config, "data", config))


def state_of(root, cycle: str, story: str) -> str:
    """The claim's state for ``story`` in ``cycle`` (plan 3.1): ``none``
    (team use off), ``here``, ``elsewhere`` (another clone holds it, or
    its file does not read) or ``free``."""
    root = root_of(root)
    if not team_on(root):
        return "none"
    claim = read(root, cycle, f"story.{story}")
    if claim is None:
        return "free"
    holder = claim.get("holder") or {}
    if not holder:
        return "elsewhere"
    return "here" if holder.get("clone", "") == clone_id(root) else "elsewhere"


def covering(relative: str) -> list[tuple]:
    """The ``(scope id, cycle, kind)`` triples whose covers take
    ``relative`` (a state-relative path); ``kind`` is ``paths`` or
    ``new`` (D1). The cycle is the covering match's own ``<cycle>`` when
    the glob names one, else the path's, else the standing one."""
    relative = str(relative)
    found = _CYCLE_RE.match(relative)
    default = found.group(1) if found else STANDING
    out: list[tuple] = []
    for template in _TEMPLATES:
        for kind in ("paths", "new"):
            cycle = _MATCHERS[(template, kind)].cover_cycle(relative, default)
            if cycle is not None:
                out.append((template, cycle, kind))
    return out


# ------------------------------------------------- the write-path guard ---


_BOUND: dict[str, dict] = {}
_BOUND_LOCK = threading.Lock()


def bind(root, run: str) -> None:
    """Bind ``run`` to this process for the guard's case 2 (D4): the
    guard judges a write against the run the caller requires. Called by
    ``runs.run_require`` through ``_bind_claims``; a run that does not
    read binds nothing."""
    root = str(root_of(root))
    record = None
    try:
        from .runs import run_read

        record = run_read(root_of(root), run)
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        record = None
    with _BOUND_LOCK:
        if record is None:
            _BOUND.pop(root, None)
            return
        _BOUND[root] = {
            "run": str(run),
            "workflow": str(record.get("workflow", "")),
            "subject": str(record.get("subject", "")),
            "stories": tuple(str(s) for s in (record.get("stories") or ())),
            "start": str(record.get("start", "")),
        }


def unbind(root) -> None:
    """Drop the run bound for ``root`` (a run that ended in this process)."""
    with _BOUND_LOCK:
        _BOUND.pop(str(root_of(root)), None)


def bound_run(root) -> dict:
    """The run bound in this process for ``root``, or ``{}``."""
    with _BOUND_LOCK:
        return dict(_BOUND.get(str(root_of(root)), {}))


#: The opening's own mark (ORCH-2160): the resolved roots for which this
#: process holds an opening's call of :func:`_opening`, kept as
#: :data:`_BOUND` is — a module-level set under a lock, never a file,
#: never a field of a record, never the environment. The guard's sparing
#: of a cycle record's creation asks this mark AND the standing opening
#: claim (:func:`_opening_claim_held`), so no state between two commands,
#: no second process and no claim that a killed opening left reads as a
#: pass. Held by tests/unit/test_co_final_product_417_round.py:
#: ::test_an_owned_opening_claim_without_an_opening_creates_nothing (no
#: state between two commands; a claim a killed opening left),
#: ::test_a_second_process_does_not_pass_while_an_opening_runs (a second
#: process), ::test_the_mark_is_taken_back_when_the_opening_raises (a
#: raised opening).
_OPENINGS: set[str] = set()
_OPENINGS_LOCK = threading.Lock()


def _opening_marked(root) -> bool:
    """Whether this process holds the opening's mark for ``root``."""
    with _OPENINGS_LOCK:
        return str(root_of(root)) in _OPENINGS


def _opening_mark(root, held: bool) -> None:
    """Set (``held`` true) or take back the opening's mark for ``root``
    in this process (ORCH-2160): one mark around the opening's one call
    of the opening function, and nothing a second process can read."""
    key = str(root_of(root))
    with _OPENINGS_LOCK:
        if held:
            _OPENINGS.add(key)
        else:
            _OPENINGS.discard(key)


def guard(path) -> None:
    """The store's write-path half of T-CLAIM (plan 3.1, D4): a refusal
    when the path lies under a claim's covers and this clone may not
    write it. A covers_new match of the unit-held story scope or of a
    run-held scope judges a creation only, and its pass-over of a
    standing file takes a decision's record alone (the state-relative
    path ends ``.json``): a decision is opened by the holder and settled
    by any person, and the record's packet is judged as on the base
    (ORCH-924, the story scope's own narrowing). The act-held open
    scopes' matches judge every write,
    under a claim that cannot be read among it. One reading stands beside
    case 2 (ORCH-2044): the creation of a cycle record —
    ``cycles/<id>/cycle.json``, the file not yet standing — passes while
    the standing ``open`` or ``open.hotfix`` claim on the mount names this
    clone as its holder AND the opening's own mark of this process stands
    (:func:`_opening_claim_held`, :func:`_opening_marked`; in product
    only the opening itself is running then, under ``sync.lock``). No
    state between two commands reads as a pass, a second process of this
    clone does not pass, and a claim that a killed opening left passes
    nothing (ORCH-2160) — held, beside each claim, by
    ``tests/unit/test_co_final_product_417_round.py``:
    ``test_an_owned_opening_claim_without_an_opening_creates_nothing``
    (no state between two commands; a claim a killed opening left),
    ``test_a_second_process_does_not_pass_while_an_opening_runs`` (a
    second process), ``test_the_mark_is_taken_back_when_the_opening_raises``
    (a raised opening) and, beside the killed opening's sentence, the two
    tests of an opening whose call ends by an interrupt or an exit
    (ORCH-2211):
    ``test_the_mark_is_taken_back_when_the_opening_is_interrupted`` and
    ``test_the_mark_is_taken_back_when_the_opening_exits``. Raises
    ``StoreRefused("claim_not_held", ...)``;
    returns quietly everywhere else."""
    path = Path(path)
    root = _root_of_path(path)
    if root is None:
        return
    relative = _relative(path, root)
    if relative is None:
        return
    covered = _guard_targets(relative)
    if not covered:
        return
    # The head of tables/work-claim-checks.toml: a check runs only while
    # team use is on. With it off neither case fires — vsdd claim take
    # refuses, claim release is team-records', so a unit a stale-looking
    # claim covers is this clone's to write (finding WR-team-claims-8).
    if not team_on(root):
        return
    mine = clone_id(root)
    bound = bound_run(root)
    stands = path.is_file()
    for scope_id, cycle, kind in covered:
        template = _TEMPLATES.get(scope_id) or _TEMPLATES["story.<id>"]
        # ORCH-571 with widen-team-handoff-r4-C1-1: covers_new is "globs
        # of files only the holder may create; anyone may change them
        # afterwards" — the pass-over of a standing file takes a
        # decision's record alone (the state-relative path ends .json),
        # the run-held cycle scope's own narrowing (ORCH-923, the ruling
        # of 2026-12-06) made for the unit-held story scope too
        # (ORCH-924: its pass-over took a standing decision's packet as
        # well, and a clone that does not hold the story opened the
        # story's settled decision again — played on a real pair,
        # co-final-product-125). "A decision's settlement is covered by
        # no claim: any person on any clone may settle any open decision"
        # names the settlement, and a settlement writes the record; the
        # packet is the holder's, judged as on the base. The act-held
        # open scopes stay out: no sentence of the table names a standing
        # cycle record's change, so that cell keeps the claim's own
        # reading, an unreadable claim among it (the moved-cells ruling
        # of 2026-12-06).
        if stands and kind == "new" and relative.endswith(".json") and (
                template.held in ("unit", "run")):
            continue
        claim = read(root, cycle, scope_id)
        if claim is None:
            if (template.id == "cycle" and not stands
                    and relative == f"cycles/{cycle}/cycle.json"
                    and _opening_marked(root)
                    and _opening_claim_held(root)):
                continue
            _guard_free(root, template, relative, bound, scope_id)
            continue
        if claim.get("unreadable"):
            raise StoreRefused("claim_not_held", not_held_message(
                relative, scope_id, "an unreadable claim"))
        holder = claim.get("holder") or {}
        if template.held in ("unit", "run") and holder \
                and holder.get("clone", "") != mine:
            raise StoreRefused("claim_not_held", not_held_message(
                relative, scope_id, holder_text(holder)))


def bound_covering(relative: str) -> list[tuple]:
    """The bound reading of :func:`covering`, with the ``story.<id>``
    scope bound to the story the path names: the claim file of a story
    scope is one per story, so a reader reads the story the covering
    match carries, not the template (D4). The binding's one home
    (finding fix-claims-sync-holder-C1-1): the write-path guard reads it
    under the ``_guard_targets`` alias below, and the sync's
    ``covering_candidates`` reads it directly, so a change to the guard's
    binding cannot leave the sync behind (ORCH-571 changed what the guard
    does with a story scope's covers_new once already)."""
    out: list[tuple] = []
    for scope_id, cycle, kind in covering(relative):
        if scope_id == "story.<id>":
            story = _matched_story(relative, kind)
            if not story:
                continue
            scope_id = f"story.{story}"
        out.append((scope_id, cycle, kind))
    return out


#: The guard's private name for :func:`bound_covering`, the guard's
#: name since D4: :func:`bound_covering` itself is the public reader of
#: the bound reading.
_guard_targets = bound_covering


def _matched_story(relative: str, kind: str) -> str:
    """The ``<id>`` group of the covering match for a story scope."""
    matcher = _MATCHERS[("story.<id>", kind)]
    for pattern in matcher.patterns:
        found = pattern.fullmatch(relative)
        if found is not None and found.groupdict().get("id"):
            return str(found.group("id"))
    return ""


#: The public reader of the ``<id>`` a state-relative path carries for the
#: story scope (WR-team-handoff-13: no reader of the underscore name).
matched_story = _matched_story


def _guard_free(root, template: Scope, relative: str, bound: dict,
                scope_id: str) -> None:
    """Case 2 of D4: no claim stands, the bound run's workflow takes the
    scope, and the run is this clone's own team-era work — refused, so a
    code path that skipped the survey cannot write another clone's unit.
    ``spec``'s files are the agents' to write and the ``open`` scopes
    cannot be told apart by path, so neither is judged here. Team use is
    the caller's question: :func:`guard` returns before both cases when
    it is off (finding WR-team-claims-8). The story is read from
    ``scope_id``, the covering match the caller already holds
    (WB-team-handoff-3): every covers path of the story scope names its
    story in the match, which the path's stem does not (a red record, a
    demo page, a holdout evaluation)."""
    if not bound or bound.get("workflow", "") not in template.workflows:
        return
    if template.held not in ("unit", "run"):
        return
    if template.id not in ("story.<id>", "cycle"):
        return
    created = _clone_created(root)
    if not created:
        return  # no clone record: not a team clone, the guard never fires
    if str(bound.get("start", "")) < created:
        return
    if template.id == "story.<id>":
        story = story_of(scope_id)
        if story and story not in bound.get("stories", ()) \
                and bound.get("subject", "") != story:
            return
    if _release_baseline_free(root, bound, relative, template):
        return
    raise StoreRefused(
        "claim_not_held",
        not_held_message(relative, template.id, "no clone"),
    )


def _release_baseline_free(root, bound: dict, relative: str, template) -> bool:
    """ORCH-2252's pass inside case 2 of D4: the release run of the clone
    that holds the cycle's claim may write the standing baseline records its
    own parts name, and nothing else under ``cycles/_standing`` — no other
    workflow's run, no release run of a clone that does not hold the cycle's
    claim, and no path the baseline's parts do not name. The names are
    gates/baseline.py's: the summary
    ``cycles/_standing/units/<name>[.<repo>].json`` (``name`` the bound run's
    own workflow) and the page records
    ``cycles/_standing/units/baseline-page.<name>[.<repo>]-<part>-<NNN>.json``
    (``part`` the create's ``contracts`` or a row of :data:`PARTS`). The
    cycle's claim is read from this clone's mount: a claim that does not
    stand or does not read is no pass, and case 2's own refusal follows.
    Held by ``tests/unit/test_co_final_product_451_round.py`` beside the
    twenty kept cells of the co-final-product-417 report's probe."""
    if template.id != "cycle" or str(bound.get("workflow", "")) != "release":
        return False
    head, _, stem = relative.rpartition("/")
    if head != f"cycles/{STANDING}/units" or not stem.endswith(".json"):
        return False
    if not _baseline_stem(stem[:-len(".json")], str(bound.get("workflow", ""))):
        return False
    from .runs import run_read

    record = run_read(root, str(bound.get("run", ""))) or {}
    cycle = str(record.get("cycle", "") or "")
    if not cycle or cycle == STANDING:
        return False
    claim = read(root, cycle, "cycle")
    if claim is None or claim.get("unreadable"):
        return False
    holder = claim.get("holder") or {}
    return bool(holder) and str(holder.get("clone", "")) == clone_id(root)


def _baseline_stem(stem: str, workflow: str) -> bool:
    """Whether a ``cycles/_standing/units`` stem names a baseline record its
    workflow's own parts write (gates/baseline.py: the summary of
    :func:`create` and the ``baseline-page`` records of :func:`create` and
    :func:`_write_part`). A page's name is not typed here a second time:
    the stem's rest is read as ``<full>-<part>-<digits>`` — ``part``
    ``contracts`` or a row of :data:`PARTS` — and passes when
    :func:`gates.baseline.page_subject`, the one home of the form (the
    ruling (K2) of co-final-product-101-r4; the same reading in
    ``state/preconditions.py``), builds the rest back from the full name
    and the number, so a page past the three-digit padding (page 1000,
    co-final-product-451-C1-2) passes with its writer and a number the
    writer would not spell (``-01``) is refused."""
    from ..gates.baseline import PARTS, page_subject

    if stem == workflow or stem.startswith(f"{workflow}."):
        return True
    if not stem.startswith("baseline-page."):
        return False
    rest = stem[len("baseline-page."):]
    for part in ("contracts", *(row.name for row in PARTS)):
        cut = rest.rfind(f"-{part}-")
        if cut <= 0:
            continue
        digits = rest[cut + len(part) + 2:]
        if not digits or not (digits.isascii() and digits.isdigit()):
            continue
        full = rest[:cut]
        if full == workflow or full.startswith(f"{workflow}."):
            if page_subject(full, part, int(digits)) == rest:
                return True
    return False


def _opening_claim_held(root) -> bool:
    """Whether the creation of a cycle record passes case 2 of D4 here
    (ORCH-2044): the standing ``open`` or ``open.hotfix`` claim on the
    mount names this clone as its holder, and the opening's own mark of
    this process stands — the guard asks both (ORCH-2160,
    :func:`_opening_marked`). The claim is read from the mount, where it
    stands from the take-in sync until the opening's unlink — and after
    an opening killed before its record, until the next full sync removes
    it (``claims_sync._open_unwritten``). The claim alone reads as a pass
    nowhere: no state between two commands reads as a pass, a second
    process of this clone does not pass (the mark is the opening's own
    process's), and a claim that a killed opening left passes nothing —
    held by ``tests/unit/test_co_final_product_417_round.py``:
    ``test_an_owned_opening_claim_without_an_opening_creates_nothing``
    (no state between two commands; a claim a killed opening left),
    ``test_a_second_process_does_not_pass_while_an_opening_runs`` (a
    second process), ``test_the_mark_is_taken_back_when_the_opening_raises``
    (a raised opening) and, beside the killed opening's sentence, the two
    tests of an opening whose call ends by an interrupt or an exit
    (ORCH-2211):
    ``test_the_mark_is_taken_back_when_the_opening_is_interrupted`` and
    ``test_the_mark_is_taken_back_when_the_opening_exits``. In
    product only ``cycles.cycle_open`` creates a cycle record, under
    ``sync.lock`` inside :func:`_opening`, so the pass reaches the
    opening's own write alone — the narrowing the two cells
    ``417-clause-own-clone-gone`` and ``417-clause-cycle-record-gone`` of
    ``co_final_product_417_breaks.json`` hold."""
    mine = clone_id(root)
    if not mine:
        return False
    for scope in ("open", "open.hotfix"):
        claim = read(root, STANDING, scope)
        if claim is None or claim.get("unreadable"):
            continue
        holder = claim.get("holder") or {}
        if holder.get("clone", "") == mine:
            return True
    return False


def _clone_created(root) -> str:
    from .clone import clone_read
    from .store import StoreCorrupt

    try:
        record = clone_read(root_of(root))
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        return ""
    return str(record.get("created", "")) if record else ""


def _root_of_path(path: Path):
    """The project root of a path under some project's ``.factory``;
    ``None`` for everything else."""
    parts = path.parts
    if ".factory" not in parts:
        return None
    index = parts.index(".factory")
    if index == 0:
        return None
    return Path(*parts[:index])


def _relative(path: Path, root) -> str | None:
    """``path`` relative to ``root``/``.factory``, ``None`` when the path
    is not a state path — ``local/`` included, which is never tracked."""
    try:
        relative = path.relative_to(Path(root) / ".factory").as_posix()
    except ValueError:
        return None
    if relative.startswith("local/") or relative == "local":
        return None
    return relative


def holder_text(holder: dict) -> str:
    """How a holder is named in the refusals: the clone id, or no clone."""
    if not holder:
        return "no clone"
    return str(holder.get("clone", "")) or "no clone"


def not_held_message(path: str, scope_id: str, holder: str) -> str:
    """The ``claim_not_held`` message (plan 3.7)."""
    return (
        f"{path} belongs to {scope_id}, held by {holder or 'no clone'}: "
        "this run may not write it. vsdd status"
    )


# --------------------------------------------------------- the messages ----


def m_held(scope_id: str, cycle: str, claim: dict) -> str:
    """M-HELD (plan 3.7): the refusal every holder-but-this-clone answer
    carries. ``WAYS`` names its ways on. The second way is TC-1's: the
    holder is asked to release."""
    holder = (claim or {}).get("holder") or {}
    if (claim or {}).get("unreadable"):
        holder = {"name": "an unreadable claim", "email": "", "clone": "", "label": ""}
    return (
        f"{scope_id} of {cycle} is held on another clone: "
        f"{holder.get('name', '')} {holder.get('email', '')}, "
        f"{holder.get('label', '')} ({holder.get('clone', '')}), "
        f"since {claim.get('at', '')}. Wait for that run to end; ask the holder "
        f"to run: vsdd claim release {scope_id} --cycle {cycle}; or, if that clone "
        f"is gone or its holder agrees, a person runs: "
        f"vsdd claim take {scope_id} --cycle {cycle}"
    )


#: The three ways on M-HELD names, in its own words (plan 3.7).
WAYS = ("wait for that run to end",
        "ask the holder to run: vsdd claim release",
        "a person runs: vsdd claim take")


def m_switch(cause: str, key: str, value: str) -> str:
    """M-SWITCH (plan 3.7): the cause and the command that turns the wish
    off again."""
    return (
        f"team use cannot be turned on while {cause}. "
        f"In your own terminal: vsdd config set {key} {value}"
    )


# ------------------------------------------------------ taking a claim -----


def _result(state: str, **fields) -> dict:
    """Every answer of :func:`take` (plan 3.2), every key always there."""
    out = {
        "ok": bool(fields.pop("ok", False)),
        "state": str(state),
        "error": "",
        "remedy": "",
        "commit": "",
        "held": [],
        "lost": [],
        "holder": {},
    }
    out.update(fields)
    return out


_budget_lock = threading.Lock()
_budget_until = 0.0


def _budget() -> float:
    """The process-wide take budget: one deadline, shared by every take
    and its syncs (D6, T-FRESH). The first call starts it, and it is
    never renewed: spent is spent, so the busy-by-budget answer stays
    reachable. The remainder is the budget every sync inside the take
    gets."""
    global _budget_until
    with _budget_lock:
        now = time.monotonic()
        if _budget_until <= 0.0:
            _budget_until = now + TAKE_BUDGET
        return _budget_until - now


def take(root, wants, *, run: str, workflow: str, subject: str = "",
         optional=(), expect=None, taken_from=None) -> dict:
    """The one way a claim is taken or changed (T-PUBLISH, plan 3.2).

    ``wants`` and ``optional`` hold ``(scope, cycle)`` pairs. Never
    raises; the answer is :func:`_result`'s. One loop over five steps —
    sync, read, build, push, take in — five rounds at most, under
    ``sync.hold`` (5.2). A kill after an accepted push leaves a claim the
    next sync brings in; otherwise a full sync removes it."""
    root = root_of(root)
    wants = tuple((str(scope), str(cycle)) for scope, cycle in wants)
    optional = tuple((str(scope), str(cycle)) for scope, cycle in optional)
    if not team_on(root):
        return _result("off", ok=True)
    hub = _hub_refusal(root)
    if hub:
        return _result("refused", error=hub, remedy="vsdd config set team.enabled false")
    from .sync import DEFAULT_BUDGET, hold, sync as run_sync
    from .sync_push import push_commit
    from .store import locked
    from .commits import state_message

    with hold(root, wait=max(_budget(), 1.0)):
        for _round in range(5):
            if _budget() <= 0.0:
                return _result("busy", error="the take budget of 30 s is spent",
                               remedy=SPENT_BUDGET_REMEDY)
            # Step 1, sync: the claims read are the remote's (T-PUBLISH).
            # The sync sees what remains of the take's budget (D6), never
            # more: the whole take — its syncs included — spends the one
            # 30 s allowance (T-FRESH, finding WR-team-claims-10), and
            # nothing spent means busy.
            remaining = _budget()
            if remaining <= 0.0:
                return _result("busy", error="the take budget of 30 s is spent",
                               remedy=SPENT_BUDGET_REMEDY)
            answer = run_sync(root, "claim", run=run,
                              budget=min(remaining, DEFAULT_BUDGET))
            if not answer.get("ok"):
                return _result(str(answer.get("state", "failed")),
                               error=str(answer.get("error", "")),
                               remedy=str(answer.get("remedy", "")))
            # Step 2, read: the claims in the mount.
            judged = _judge(root, wants, optional, run=run, expect=expect,
                            taken_from=taken_from)
            if judged["state"] != "work":
                return judged
            head = _mount_head(root)
            remote = _remote_of(root)
            if not head or not remote:
                return _result("missing" if not remote else "failed",
                               error="no remote carries the state branch"
                               if not remote else "the mount has no head")
            # Step 3, build: one commit on the synced head, the claim
            # files and nothing else (fact F1). Each record is measured
            # against the cap before anything is built, so a record over
            # ``CLAIM_CAP`` is refused with nothing pushed (5.1's last row).
            payload = []
            for scope, cycle in judged["pendings"]:
                record = _record(
                    root, scope=scope, cycle=cycle, run=run,
                    workflow=_workflow_of(scope, workflow),
                    subject=_subject_of(scope, subject),
                    taken_from=taken_from)
                size = len((json.dumps(record, indent=2, ensure_ascii=False)
                            + "\n").encode("utf-8"))
                if size > CLAIM_CAP:
                    return _result(
                        "refused",
                        error=(f"the claim record for {scope} of {cycle} is "
                               f"{size} bytes; the cap is {CLAIM_CAP}; "
                               "shorten the holder's identity or label"),
                        remedy="vsdd status shows the identity the claim would carry")
                payload.append((rel(scope, cycle), record))
            try:
                with locked(root, "sync.lock"):
                    commit = _claim_commit(
                        Path(root) / ".factory", head, payload,
                        message=state_message(root, "work claims", run=run),
                    )
            except (GitError, OSError, ValueError) as exc:
                return _result("failed", error=f"the claim commit was not built: {exc}")
            if commit is None:
                return _result("failed", error="the claim commit was not built")
            # Step 4, push: leased to the synced head (5.3).
            try:
                pushed = push_commit(root, commit, built_on=head, remote=remote,
                                     timeout=30)
            except GitError as exc:
                return _result("failed", commit=commit, error=str(exc))
            verdict = str(pushed.get("verdict", ""))
            if verdict == "lost_race":
                continue  # the next round's sync brings the winner's claim in
            if verdict == "unknown":
                from .sync import record_unknown

                record_unknown(root, commit)
                return _result("unpushed", commit=commit,
                               error=str(pushed.get("error", "the push got no answer")))
            if verdict != "accepted":
                return _result({"missing": "missing", "rewritten": "rewritten"}.get(
                    verdict, "refused"), commit=commit,
                    error=str(pushed.get("error", "the remote did not take the push")))
            # Step 5, take in: the mount takes the pushed commit, out of
            # what remains of the take's budget (finding
            # WR-team-claims-10).
            remaining = _budget()
            if remaining <= 0.0:
                return _result("busy", commit=commit,
                               error="the take budget of 30 s is spent",
                               remedy=SPENT_BUDGET_REMEDY)
            answer = run_sync(root, "claim", run=run,
                              budget=min(remaining, DEFAULT_BUDGET))
            if not answer.get("ok"):
                return _result(str(answer.get("state", "failed")), commit=commit,
                               error=str(answer.get("error", "")),
                               remedy=str(answer.get("remedy", "")))
            final = _held_answer(root, wants, optional, commit=commit)
            if final is not None:
                return final
            # The take carried (T-PUBLISH): each taken scope's claim — the
            # wants, and each optional pair whose claim names this clone in
            # the mount when the loop below reads it again, behind the final
            # read — names this clone in the mount again,
            # so its entry of that cycle leaves the flush row's lost list —
            # the lost-claim exclusion's exit (ORCH-2251, the ruling (P1)(a)
            # of co-final-product-468-r2). An optional pair whose claim does
            # not stand in the mount keeps its entry, and a loss that stands
            # keeps its entry. This clone's own closing checkpoint then
            # publishes the record with the claim's removal, never the
            # removal ahead of the work it covered.
            from .claims_sync import forget_lost

            mine = clone_id(root)
            for scope, cycle in wants:
                forget_lost(root, scope, cycle)
            for scope, cycle in optional:
                carried = read(root, cycle, scope)
                if carried is None or carried.get("unreadable"):
                    continue
                carried_holder = carried.get("holder") or {}
                if carried_holder.get("clone", "") == mine:
                    forget_lost(root, scope, cycle)
            held_ids = [scope for scope, _cycle in wants]
            held_ids += [scope for scope, _cycle in optional
                         if scope not in held_ids]
            return _result("held", ok=True, commit=commit, held=held_ids)
    return _result("busy", error="five rounds of takes lost to other clones")


def _workflow_of(scope: str, workflow: str) -> str:
    """The workflow a claim of ``scope`` names: the story's own for a
    story scope, the caller's otherwise."""
    story = story_of(scope)
    return "story" if story else str(workflow)


def _subject_of(scope: str, subject: str) -> str:
    story = story_of(scope)
    return story or str(subject)


def _judge(root, wants, optional, *, run: str = "", expect=None,
           taken_from=None) -> dict:
    """The read step (5.2): ``elsewhere``, ``changed``, ``held`` when
    nothing is to write, or the work: the wants and free optionals the
    commit takes, beside the optionals another clone holds. A claim this
    clone holds that names another run is pending again — entered again,
    the claim is rewritten with the new run (T-CLAIM)."""
    pendings: list[tuple[str, str]] = []
    lost: list[dict] = []
    held: list[str] = []
    for scope, cycle in wants:
        claim = read(root, cycle, scope)
        if expect is not None:
            try:
                data = claim_path(root, cycle, scope).read_bytes()
            except OSError:
                data = b""
            if data != expect:
                return _result("changed", error=(
                    f"{scope} of {cycle} changed between what was shown and this push")
                )
        if claim is None:
            pendings.append((scope, cycle))
            continue
        if claim.get("unreadable"):
            if taken_from is None:
                return _result("elsewhere", error=m_held(scope, cycle, claim))
            # A takeover is the one take that rewrites an unreadable
            # claim (T-TAKEOVER): the rewrite is the remedy status names.
            pendings.append((scope, cycle))
            continue
        if not claim.get("holder"):
            return _result("elsewhere", error=m_held(scope, cycle, claim))
        holder = claim.get("holder") or {}
        if taken_from is None and holder.get("clone", "") != clone_id(root):
            # A takeover (taken_from given) is the one take that may
            # replace a foreign holder (T-TAKEOVER); every other take of
            # a held scope is refused with the holder named (T-CLAIM).
            return _result("elsewhere", holder=dict(holder),
                           error=m_held(scope, cycle, claim),
                           remedy=f"vsdd claim take {scope} --cycle {cycle}")
        if taken_from is not None or (expect is None
                                      and str(claim.get("run", "")) != str(run)):
            # a takeover always rewrites; a claim this clone holds that
            # names another run is entered again with the new run (T-CLAIM)
            pendings.append((scope, cycle))
            continue
        held.append(scope)
    for scope, cycle in optional:
        claim = read(root, cycle, scope)
        if claim is None:
            pendings.append((scope, cycle))
            continue
        holder = dict(claim.get("holder") or {})
        if claim.get("unreadable"):
            # An unreadable claim is another holder's (5.4 (1)): lost,
            # never this clone's (finding WR-team-claims-15).
            lost.append({"scope": scope, "cycle": cycle, "holder": holder or {
                "name": "an unreadable claim", "email": "", "clone": "", "label": "",
            }})
        elif holder and holder.get("clone", "") != clone_id(root):
            lost.append({"scope": scope, "cycle": cycle, "holder": holder})
        else:
            held.append(scope)
    if not pendings:
        return _result("held", ok=True, held=held, lost=lost)
    return {"state": "work", "pendings": pendings, "lost": lost, "held": held}


def _held_answer(root, wants, optional, *, commit: str = "") -> dict | None:
    """The final read after the take-in: each wanted scope, and each
    optional one not lost, names this clone in the mount (plan 3.2).
    ``None`` when every claim is in."""
    held: list[str] = []
    lost: list[dict] = []
    for scope, cycle in wants:
        claim = read(root, cycle, scope)
        holder = (claim or {}).get("holder") or {}
        if claim is None or claim.get("unreadable") or not holder:
            return _result(
                "elsewhere", commit=commit, lost=lost, held=held,
                error=(f"the remote took the push and {scope} of {cycle} is not "
                       "this clone's claim in the mount"),
            )
        if holder.get("clone", "") != clone_id(root):
            lost.append({"scope": scope, "cycle": cycle, "holder": dict(holder)})
        else:
            held.append(scope)
    for scope, cycle in optional:
        claim = read(root, cycle, scope)
        holder = dict(((claim or {}).get("holder")) or {})
        if claim is None:
            continue
        if claim.get("unreadable"):
            lost.append({"scope": scope, "cycle": cycle, "holder": holder or {
                "name": "an unreadable claim", "email": "", "clone": "", "label": "",
            }})
        elif holder and holder.get("clone", "") != clone_id(root):
            lost.append({"scope": scope, "cycle": cycle, "holder": holder})
        elif holder:
            held.append(scope)
    if lost:
        return _result("elsewhere", commit=commit, held=held, lost=lost,
                       error="a scope was named another clone at the take-in")
    return None


def _mount_head(root) -> str:
    try:
        return run_git(Path(root) / ".factory", "rev-parse", "--verify", "--quiet",
                       "HEAD", check=False).strip()
    except (GitError, OSError):
        return ""


def remote_of(root) -> str:
    """The remote the state branch travels over: the clone record's, else
    the T-REMOTE reading of the branch. The one public reader (the mint's
    and the opening's calls read it here; WR-team-handoff-13's one home)."""
    from .clone import clone_read
    from .mount import STATE_BRANCH
    from .store import StoreCorrupt

    try:
        record = clone_read(root)
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        record = None
    named = str(((record or {}).get("sync") or {}).get("remote", ""))
    if named:
        return named
    from .remotes import branch_remote

    try:
        choice = branch_remote(root, STATE_BRANCH)
    except (GitError, OSError, ValueError):
        return ""
    return str(getattr(choice, "remote", "")) if getattr(choice, "ok", False) else ""


#: The former private name of :func:`remote_of`.
_remote_of = remote_of


def _identity(root) -> dict:
    """The holder object of a claim this clone writes: the preflight's
    identity line (split at the last `` <``), the clone record's id and
    label (plan 3.1; 5.4 (3))."""
    from .clone import clone_read
    from .store import StoreCorrupt
    from . import preflight

    name, email = "", ""
    line = preflight.identity(root_of(root))
    if line.get("status") == "ok":
        person = str(line.get("message", ""))
        cut = person.rfind(" <")
        if cut > 0 and person.endswith(">"):
            name, email = person[:cut], person[cut + 2:-1]
        else:
            name = person
    label, cid = "", clone_id(root)
    try:
        record = clone_read(root_of(root))
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        record = None
    if record:
        label = str(record.get("label", ""))
        cid = cid or str(record.get("id", ""))
    return {"name": name, "email": email, "clone": cid, "label": label}


#: The public name the status section reads the holder identity by
#: (finding WR-team-claims-16: shared helpers carry public names).
identity = _identity


def _record(root, *, scope: str, cycle: str, run: str, workflow: str,
            subject: str, taken_from=None) -> dict:
    """One claim record (records/work-claim.md; the schema's fields)."""
    from .preflight import plugin_version
    from .store import now as now_stamp

    record = {
        "schema": 1,
        "scope": scope,
        "cycle": cycle,
        "workflow": str(workflow),
        "subject": str(subject),
        "holder": _identity(root),
        "run": str(run),
        "at": now_stamp(),
        "plugin": plugin_version() or "",
    }
    if taken_from:
        record["taken_from"] = dict(taken_from)
    return record


#: The public name the sync's rows build a claim record by (finding
#: WR-team-claims-16: shared helpers carry public names).
build_record = _record


def _claim_commit(base: Path, head: str, paths, *, message: str = "") -> str | None:
    """Fact F1: one commit on ``head`` whose only change is the claim
    files, built with a temporary index; the mount untouched and its
    status empty. The message is the caller's — the team flush's message
    with its trailers (``commits.state_message``). The caller holds
    ``sync.lock``. Answers the commit id, ``None`` for a fault."""
    import os

    fd, tmp_index = tempfile.mkstemp(prefix="vsdd-claims-", suffix=".index")
    os.close(fd)
    environment = {"GIT_INDEX_FILE": tmp_index}
    try:
        run_git(base, "read-tree", head, env=environment)
        for relative, record in paths:
            text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
            blob = run_git(base, "hash-object", "-w", "--stdin",
                           input=text, env=environment).strip()
            run_git(base, "update-index", "--add", "--cacheinfo",
                    f"100644,{blob},{relative}", env=environment)
        tree = run_git(base, "write-tree", env=environment).strip()
        commit = run_git(base, "commit-tree", tree, "-p", head,
                         input=message or COMMIT_TITLE).strip()
        return commit
    except (GitError, OSError, ValueError):
        return None
    finally:
        try:
            os.unlink(tmp_index)
        except OSError:
            pass


# ------------------------------------------------- the opening and admit ---


def _hub_refusal(root) -> str:
    """P8: team use at a hub is not designed. A hub is
    ``project.layout == "hub"`` or any ``[[repo]]`` entry, read from the
    configuration this clone holds. ``""`` when the project is no hub."""
    from ..config import ConfigError, load as load_config

    try:
        config = load_config(Path(root_of(root)) / ".factory" / "factory.toml")
    except (ConfigError, OSError, ValueError, TypeError):
        return ""
    data = getattr(config, "data", {})
    if not isinstance(data, dict):
        return ""
    repos = data.get("repo")
    layout = str((data.get("project") or {}).get("layout", "single"))
    if repos or layout == "hub":
        return m_switch("a hub carries team use with it badly", "team.enabled", "false")
    return ""


def admit_claim(root, cycle: str, story: str, run: str) -> None:
    """The admission's claim (plan 3.1, D2): a take of the story's scope
    unless team use is off or the claim is here already. ``claim_held``
    with M-HELD only when another clone holds the scope; every other
    not-ok answer of :func:`take` — a sync that failed, the budget, an
    unpushed commit — is raised with the take's own error and remedy
    (finding WR-team-claims-6)."""
    from .admission import AdmissionError

    state = state_of(root, cycle, story)
    if state in ("none", "here"):
        return
    scope = f"story.{story}"
    answer = take(root, [(scope, cycle)], run=run, workflow="story", subject=story)
    if not answer.get("ok"):
        if str(answer.get("state", "")) == "elsewhere":
            claim = read(root, cycle, scope) or {}
            raise AdmissionError("claim_held", m_held(scope, cycle, claim))
        message = str(answer.get("error", "the claim was not taken"))
        remedy = str(answer.get("remedy", ""))
        raise AdmissionError("claim_not_taken",
                             f"{message}{' — ' + remedy if remedy else ''}")


def takeover(root, scope: str, cycle: str, *, note: str = "") -> dict:
    """T-TAKEOVER's rewrite of a claim (plan 3.5): this clone as holder,
    an empty run, the old holder in ``taken_from`` with the note. The
    claim's bytes as they stand are the ``expect`` of the push: a claim
    that changed since the command showed it ends ``changed``. Every
    answer carries the command's keys (``scope``, ``cycle``, ``claim``,
    ``taken_from``, ``pushed``), whatever state it ends at."""
    shown = _bytes_of(root, cycle, scope)
    claim = read(root, cycle, scope)
    if claim is None:
        return _result("free", scope=scope, cycle=cycle, claim={},
                       taken_from={}, pushed={},
                       error=f"no claim stands for {scope} in {cycle}; "
                       "start the workflow instead")
    holder = claim.get("holder") or {}
    if claim.get("unreadable"):
        # An unreadable claim is rewritten: `vsdd claim take` is the
        # remedy status names for it (T-TAKEOVER; 5.4 (1) — the unreadable
        # file is held by somebody else, and the person shows it first).
        old = {
            "name": "an unreadable claim",
            "email": "",
            "clone": "",
            "label": str(claim.get("unreadable", "")),
            "at": str(claim.get("at", "")),
            "note": str(note),
        }
        return take(root, [(scope, cycle)], run="", workflow=str(claim.get("workflow", "")),
                    subject=str(claim.get("subject", "")), taken_from=old, expect=shown)
    if holder and str(holder.get("clone", "")) == clone_id(root):
        return _result("own", scope=scope, cycle=cycle, claim=claim,
                       taken_from={}, pushed={},
                       error=f"{scope} of {cycle} is this clone's claim already")
    old = {
        "name": str(holder.get("name", "")),
        "email": str(holder.get("email", "")),
        "clone": str(holder.get("clone", "")),
        "label": str(holder.get("label", "")),
        "at": str(claim.get("at", "")),
        "note": str(note),
    }
    return take(root, [(scope, cycle)], run="", workflow=str(claim.get("workflow", "")),
                subject=str(claim.get("subject", "")), taken_from=old, expect=shown)


def _bytes_of(root, cycle: str, scope: str) -> bytes:
    """The claim file's bytes as the mount holds them, for ``expect``."""
    try:
        return claim_path(root, cycle, scope).read_bytes()
    except OSError:
        return b""


def _claimed_opening(function):
    """The decorator of ``cycles.cycle_open`` (T-OPEN, plan 3.4): with
    team use on, the opening holds ``sync.lock``, takes the ``open``
    scope its ``kind`` argument names, calls the opening, unlinks the
    claim and syncs, so the claim's removal, the new cycle record and
    the opening's change request reach the remote in the opening's own
    push (5.2)."""

    import functools

    @functools.wraps(function)
    def opener(project, *, kind: str, title: str, request: str, id=None,
               baseline: str = "", now=None, **rest):
        root = root_of(project)
        if not team_on(root):
            return function(project, kind=kind, title=title, request=request,
                            id=id, baseline=baseline, now=now, **rest)
        scope = "open.hotfix" if kind == "hotfix" else "open"
        return _opening(root, function, scope=scope, kind=kind, title=title,
                        request=request, id=id, baseline=baseline, now=now, **rest)

    return opener


def _opening(root, function, *, scope: str, kind: str, title: str, request: str,
             id=None, baseline: str = "", now=None, **rest):
    """The opening under a claim of ``scope``: sync, take the claim
    (build and push, one round), open, then unlink the claim and sync —
    the cycle record, the claim's removal and the opening's change
    request travel in the opening's own push (5.2: an opening killed
    before its record leaves a claim the next full sync removes, after
    it a record that sync publishes)."""
    from .sync import DEFAULT_BUDGET, hold, sync as run_sync
    from .sync_push import push_commit
    from .commits import state_message
    from .mount import STATE_BRANCH

    if not _remote_of(root):
        # no remote carries the state branch: nothing to claim against
        return function(root, kind=kind, title=title, request=request,
                        id=id, baseline=baseline, now=now, **rest)

    with hold(root, wait=max(_budget(), 1.0)):
        if _budget() <= 0.0:
            raise StoreRefused(
                "claim_held",
                f"the take budget of 30 s is spent: {SPENT_BUDGET_REMEDY}")
        remaining = _budget()
        answer = run_sync(root, "open", run="",
                          budget=min(remaining, DEFAULT_BUDGET))
        if not answer.get("ok"):
            raise StoreRefused("claim_held", str(answer.get("error", "")))
        claim = read(root, STANDING, scope)
        holder = (claim or {}).get("holder") or {}
        if claim is not None and not claim.get("unreadable") \
                and holder.get("clone", "") != clone_id(root):
            raise StoreRefused("claim_held", m_held(scope, STANDING, claim))
        if claim is None or claim.get("unreadable"):
            head = _mount_head(root)
            remote = _remote_of(root)
            record_now = _record(root, scope=scope, cycle=STANDING, run="",
                                 workflow="", subject="")
            commit = _claim_commit(
                Path(root) / ".factory", head,
                [(rel(scope, STANDING), record_now)],
                message=state_message(root, "work claims"),
            ) if head and remote else None
            if commit is None:
                raise StoreRefused("claim_held", "the claim commit was not built")
            pushed = push_commit(root, commit, built_on=head, remote=remote,
                                 timeout=30)
            verdict = str(pushed.get("verdict", ""))
            if verdict == "missing":
                raise StoreRefused(
                    "claim_held",
                    f"the state branch {STATE_BRANCH} is gone from the "
                    f"remote {remote}: the claim cannot be taken; "
                    "vsdd status")
            if verdict == "lost_race":
                raise StoreRefused(
                    "claim_held",
                    f"{TAKE_LOST}: the state branch on the remote moved "
                    "while the claim was pushed; run the command again: "
                    "it syncs first and reads any claim that arrived; "
                    "vsdd status")
            if verdict != "accepted":
                raise StoreRefused("claim_held",
                                   str(pushed.get("error", "")))
            # The claim is taken in before the opening runs, so the
            # unlink below is a tracked deletion the closing sync
            # commits — the claim's removal really reaches the remote
            # (finding WR-team-claims-2, part 3), out of what remains of
            # the take's budget (finding WR-team-claims-10).
            remaining = _budget()
            if remaining <= 0.0:
                raise StoreRefused(
                    "claim_held",
                    f"the take budget of 30 s is spent: {SPENT_BUDGET_REMEDY}")
            taken_in = run_sync(root, "open", run="",
                                budget=min(remaining, DEFAULT_BUDGET))
            if not taken_in.get("ok"):
                raise StoreRefused("claim_held", str(taken_in.get("error", "")))
        _opening_mark(root, True)
        try:
            try:
                record = function(root, kind=kind, title=title,
                                  request=request, id=id, baseline=baseline,
                                  now=now, **rest)
            finally:
                _opening_mark(root, False)
        except Exception:
            _unlink_claim(root, scope, STANDING)
            run_sync(root, "open", run="",
                     budget=min(max(_budget(), 1.0), DEFAULT_BUDGET))
            raise
        _unlink_claim(root, scope, STANDING)
        cycle_id = str((record or {}).get("id", "")) if isinstance(record, dict) else ""
        # The closing sync runs whatever the budget says — the unlink is
        # done, and its commit travels here or with the next sync — but
        # it asks for no more than what remains (finding
        # WR-team-claims-10), at least the one second the lock's wait has.
        remaining = max(_budget(), 1.0)
        run_sync(root, "open",
                 paths=_opening_paths(root, cycle_id, scope, request),
                 budget=min(remaining, DEFAULT_BUDGET))
        return record


def _opening_paths(root, cycle_id: str, scope: str, request: str = "") -> tuple:
    """The paths the opening's closing sync flushes: the cycle record, the
    claim and — where the opening's request's id is one the requests' own
    pattern takes (``vsdd.state.requests.REQUEST_ID_RE``, a full match: a
    product cycle's ``brief`` names no file and adds no path) — the
    request's file ``requests/<id>.md``, named only where the cycle
    record's own path is named, so the opening's change request travels
    in the opening's own push (plan 3.4, ORCH-2446); the record's, when
    the opening wrote none."""
    from .requests import REQUEST_ID_RE

    paths = []
    if cycle_id:
        try:
            safe_segment(cycle_id)
            paths.append(f"cycles/{cycle_id}/cycle.json")
        except StoreRefused:
            pass
        else:
            if request and REQUEST_ID_RE.fullmatch(request):
                paths.append(f"requests/{request}.md")
    try:
        paths.append(rel(scope, STANDING))
    except ClaimError:
        pass
    return tuple(paths)


def _unlink_claim(root, scope: str, cycle: str) -> None:
    """The claim file's unlink in the mount, under ``flush.lock`` (5.2:
    the next flush commits the deletion)."""
    from .store import locked

    with locked(root, "flush.lock"):
        Path(claim_path(root, cycle, scope)).unlink(missing_ok=True)

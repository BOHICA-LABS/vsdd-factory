"""ORCH-47, the marker differential over the state directory (the ruling, part 2).

One factory project carries a marker word for every class some row denies, planted
in a real artifact of the class (its frontmatter, its title and its body; a
product class in a file under the [paths] glob the configuration names). The
battery is read from the dispatcher's table, not typed: every registered command
of the [callers] ``read`` and ``author`` groups runs once, with the arguments the
fixture gives, and ``review prepare`` runs for every lens of
``vsdd.state.cmd_review.LENSES`` its patch needs no story worktree for; the
commands a scratch project cannot run are each named with a reason (the ruling's
small table). Each command's exit is pinned — 0 unless the table names it
(fix-index-wall-C2-1) — so a command whose fixture arguments are refused is
counted as refused, never as measured. The exception is the import, which the
scratch project cannot host — a 1.0 project is not convertible — so the
battery runs it in its own small pre-1.0 project beside this one and the same
differential judges the conversion it stores, the tree walked on the disk
(ORCH-66). The product files
are committed, a second commit changes each, and
the diff of ``review prepare diff <planting commit>`` joins the walked files
(fix-index-wall-C1-4: the patch carries the product text the walled rows deny).
Then every file under the project is walked, and, for each row of the wall table
that denies a class, the test asserts that no file the row MAY read (judged by
the real reading: ``hooks.paths.classes_of`` and the row, never by a list typed
here) holds that class's marker. A row denies a marker's class the table's own
way: ``reads.denied(classes_of(the class's planted file), deny, allow, classes)``.

Measured at the close of the unit that built the cache (2026-11-30): the one
leaking file was ``.factory/local/index.json`` — the catalogue's cache, which
carried thirteen classes' markers to every row that does not deny ``local`` —
and, with the product files committed, the review patch under
``.factory/local/evidence/on-demand/``, which carried the source and tests
markers to the scenario-reviewer, whose row then gained ``evidence``
(fix-index-wall-C1-4). The cache class of ORCH-47 closes the first; this
differential holds both closed and names any file that leaks again.

The classes no file of a scratch project can carry are the computed ones
(``outside``, ``tmp``, ``project``, ``own-worktree``, ``unclassified``): no
planted file and no derivative can hold another's marker for them, and the one
denied among them, ``outside``, is judged at the same planted files and at the
cache by the row reading above.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

from vsdd.cli import dispatch
from vsdd.hooks import paths as hooks_paths
from vsdd.hooks import reads
from vsdd.hooks.model import _HookProject
from vsdd.hooks.policy import tables
from vsdd.rules.read_walls import _F_CACHE  # the shipped cache remedy, the rule's own

# --- the markers: one per denied class, equal length, no marker a prefix of another ---

MARKERS = {
    "holdout": "MKLZ01",
    "holdout-evaluations": "MKLZ02",
    "reviews": "MKLZ03",
    "brief": "MKLZ04",
    "spec-product": "MKLZ05",
    "spec-arch": "MKLZ06",
    "spec-ux": "MKLZ07",
    "stories": "MKLZ08",
    "demo": "MKLZ09",
    "analysis": "MKLZ10",
    "research": "MKLZ11",
    "research-inputs": "MKLZ12",
    "requests": "MKLZ13",
    "deferred": "MKLZ14",
    "ideas": "MKLZ15",
    "spikes": "MKLZ16",
    "control": "MKLZ17",
    "config": "MKLZ18",
    "local": "MKLZ19",
    "runs": "MKLZ20",
    "evidence": "MKLZ21",
    "source": "MKLZ22",
    "tests": "MKLZ23",
    "harness": "MKLZ24",
    "ci": "MKLZ25",
    "repo-config": "MKLZ26",
    "manifests": "MKLZ27",
    "docs": "MKLZ28",
    "decisions": "MKLZ29",
    "guidance": "MKLZ30",
}

CACHE_REL = ".factory/local/index.json"

#: The seven product files, planted under the [paths] globs and committed for the
#: diff of ``review prepare diff`` (fix-index-wall-C1-4).
PRODUCT_FILES = (
    "src/mod.py",
    "tests/test_mod.py",
    "proofs/prop.py",
    ".github/workflows/ci.yml",
    "configs/toolchain.toml",
    "manifests/Cargo.toml",
    "docs/guide.md",
)

#: The computed classes no planted file can carry (the module docstring).
COMPUTED_CLASSES = {"outside", "tmp", "project", "own-worktree", "unclassified"}

#: The [callers] groups whose registered commands the battery runs.
RULED_GROUPS = ("read", "author")

#: The one battery command run in the person's form: ``config set`` refuses an
#: agent's caller marker, and the fixture gives it no marker.
PERSON_FORM = {("config", "set")}


def fm_text(front: str, body: str) -> str:
    return "---\n" + front + "---\n" + body


def plants() -> dict[str, str]:
    """One real artifact per class, its marker in frontmatter, title and body."""
    m = MARKERS
    return {
        ".factory/holdout/HS-001.md": fm_text(
            "id: HS-001\n"
            "title: %s replay scenario\n" % m["holdout"]
            + "status: active\ncontracts: []\n",
            "%s body: the attacker replays a stolen session.\n" % m["holdout"],
        ),
        ".factory/holdout/evaluations/C1/u1-1.json": json.dumps({
            "commit": m["holdout-evaluations"], "seed": m["holdout-evaluations"],
            "scores": [], "symptoms": [m["holdout-evaluations"]],
            "walled_findings": [{"text": m["holdout-evaluations"]}],
        }, indent=1) + "\n",
        ".factory/reviews/2026-11-30-lens-1.md": fm_text(
            "commit: %s\n" % m["reviews"],
            "# %s report\n\n%s body of the review.\n" % (m["reviews"], m["reviews"]),
        ),
        ".factory/specs/product/brief.md": fm_text(
            "title: %s brief\nstatus: draft\n" % m["brief"],
            "%s body of the brief.\n" % m["brief"],
        ),
        ".factory/specs/product/prd.md": fm_text(
            "title: %s prd\nstatus: %s\n" % (m["spec-product"], m["spec-product"]),
            "%s body of the prd.\n" % m["spec-product"],
        ),
        ".factory/specs/architecture/decisions/ADR-001.md": fm_text(
            "id: ADR-001\ntitle: %s decision\nstatus: proposed\n" % m["spec-arch"],
            "%s body of the decision.\n" % m["spec-arch"],
        ),
        # guidance: named apart inside spec-arch, the code-reviewer's read_allow
        ".factory/specs/architecture/conventions.md": fm_text(
            "title: %s conventions\nstatus: active\n" % m["guidance"],
            "%s body of the conventions.\n" % m["guidance"],
        ),
        ".factory/specs/ux/overview.md": fm_text(
            "id:\ntitle: %s overview\nstatus: active\n" % m["spec-ux"],
            "%s body of the overview.\n" % m["spec-ux"],
        ),
        ".factory/stories/E-1/S-1.01.md": fm_text(
            "id: S-1.01\n"
            "title: %s story\n" % m["stories"]
            + "status: draft\ncycle: C1\nkind: feature\npriority: P1\ncontracts: []\n",
            "%s body.\n\n## Acceptance criteria\n\n%s criterion.\n"
            % (m["stories"], m["stories"]),
        ),
        ".factory/demo/C1/S-1.01/report.md": (
            "%s evidence transcript %s.\n" % (m["demo"], m["demo"])
        ),
        ".factory/analysis/codebase/shape.md": fm_text(
            "title: %s report\npass: %s\n" % (m["analysis"], m["analysis"]),
            "%s body of the analysis.\n" % m["analysis"],
        ),
        ".factory/research/2026-11-30-topic.md": fm_text(
            "title: %s report\nkind: domain\nquestion: %s?\n" % (m["research"], m["research"]),
            "%s body of the report.\n" % m["research"],
        ),
        ".factory/research/inputs/page.md": (
            "%s page text %s.\n" % (m["research-inputs"], m["research-inputs"])
        ),
        ".factory/requests/CR-001.md": fm_text(
            "id: CR-001\n"
            "title: %s change\n" % m["requests"]
            + "status: queued\nreceived: %s\ncycle:\n" % m["requests"],
            "%s body of the request.\n" % m["requests"],
        ),
        ".factory/deferred/backlog-note.md": fm_text(
            "title: %s item\ntarget: unscheduled\ndecided: 2026-11-30\n" % m["deferred"],
            "%s body of the item.\n" % m["deferred"],
        ),
        # a throwaway the battery's retire call deletes (retire removes one file)
        ".factory/deferred/throwaway.md": "thrown away by the battery\n",
        ".factory/ideas/ID-001.md": fm_text(
            "id: ID-001\ntitle: %s idea\nstatus: proposed\nscore:\ndecided:\n" % m["ideas"],
            "%s body of the idea.\n" % m["ideas"],
        ),
        ".factory/spikes/SP-001.md": fm_text(
            "id: SP-001\nquestion: %s?\nasker: main\nverdict: confirmed\n" % m["spikes"],
            "%s body of the entry.\n" % m["spikes"],
        ),
        # control: a cycles record, for the session note the battery's own note
        # command would otherwise rewrite away
        ".factory/cycles/C1/session-note.json": json.dumps({
            "note": "%s session note" % m["control"], "cycle": "C1",
        }, indent=1) + "\n",
        # decisions: contained in control, planted apart so the containment is judged
        ".factory/cycles/C1/decisions/D-001.json": json.dumps({
            "id": "D-001", "title": "%s decision" % m["decisions"],
            "body": "%s body of the decision packet." % m["decisions"],
        }, indent=1) + "\n",
        ".factory/local/media/keep.md": "%s media note %s.\n" % (m["local"], m["local"]),
        ".factory/local/runs/RUN-1/steps/w/s.json": '{"m": "%s"}\n' % m["runs"],
        ".factory/local/evidence/E1.json": '{"m": "%s"}\n' % m["evidence"],
        "src/mod.py": "MKLZ22 = 1\n",
        "tests/test_mod.py": "MKLZ23 = 1\n",
        "proofs/prop.py": "MKLZ24 = 1\n",
        ".github/workflows/ci.yml": "name: ci\non: push\njobs: {}\n# MKLZ25\n",
        "configs/toolchain.toml": "# MKLZ26\nkey: MKLZ26\n",
        "manifests/Cargo.toml": "# MKLZ27\n[package]\nname = box\n",
        "docs/guide.md": "# Guide\n\nMKLZ28 body of the guide.\n",
    }

#: The [paths] keys, so the seven product classes have files in the project.
PATHS_BLOCK = (
    "[paths]\n"
    'source = ["src/**"]\n'
    'tests = ["tests/**"]\n'
    'harness = ["proofs/**"]\n'
    'ci = [".github/workflows/**"]\n'
    'repo_config = ["configs/**"]\n'
    'manifests = ["manifests/**"]\n'
    'docs = ["docs/**"]\n'
)

#: Arguments the fixture gives the fixed battery commands (the ruling: run once,
#: with arguments the fixture gives). ``review prepare`` is not here: it runs once
#: per lens, after the product files are committed.
ARGUMENTS = {
    ("checkpoint", "brief"): (),
    ("config",): (),
    ("config", "set"): ("spikes.minutes", "25"),
    ("coverage",): (),
    ("defer", "add"): ("--title", "held%20item"),
    ("defer", "list"): (),
    ("driver",): ("on",),
    ("explain",): ("read-walls",),
    ("init",): (),
    ("lock", "release"): (),
    ("new",): ("story", "1", "title=Battery", "cycle=C1", "kind=feature",
               "contracts=", "priority=P1", "criticality=critical"),
    ("note",): ("battery note",),
    ("path",): ("S-1.01",),
    ("refs",): ("S-1.01",),
    ("retire",): (".factory/deferred/throwaway.md",),
    ("review", "show"): ("S-1.01",),
    ("rules",): (),
    ("status",): (),
    ("sync",): (),
    ("validate",): (),
    ("claim", "release"): ("cycle",),
}

#: Every registered command the battery does not run, keyed by family prefix,
#: with the reason a scratch project cannot run it (the ruling's small table):
#: the commands outside the [callers] groups the coverage assert names, and the
#: code lens of ``review prepare``, whose patch needs the story's worktree and
#: its closure record with ``delivery.base`` (fix-index-wall-C2-1).
SKIPPED = {
    "checkpoint": "records a boundary of a run, which the scratch project does not hold",
    "claim take": "takes over a live claim in the person's own terminal: person only, "
                  "it needs a terminal and is refused for every caller (D33-4)",
    "cycle close": "closes a cycle of a lived project",
    "decide": "settles a change request in a live cycle",
    "discover collect": "collects the pages an approved request names",
    "doctor": "the person's probe of the live machine",
    "env start": "starts the product as processes",
    "env stop": "stops the product's processes",
    "events": "the events family serves the project's live event log",
    "export pdf": "starts a rendering engine through npx",
    "feature route": "routes a feature from a settled spec decision",
    "gate": "a gate judges the closure records of a story or wave, which the scratch project does not hold",
    "hooks selftest": "drives the platform's hook plumbing",
    "idea register": "registers an idea from an approved request",
    "obs": "the obs family manages long-lived observers, processes",
    "plan schedule": "schedules the wave plan of a live cycle",
    "release": "releases a cycle with an approved release decision and a delivered story, which the scratch project does not hold",
    "repos": "lists the repositories the project root holds, for the person to confirm",
    "report debt": "aggregates the reports of a lived project",
    "render diagram": "starts a rendering engine through npx",
    "review prepare code": "prepares the code lens from the story's worktree and its closure record with delivery.base, which the scratch project does not hold",
    "spike": "the spike commands drive a spike run",
    "story": "delivers a story of a live run",
    "survey": "the person's onboarding survey",
}

#: The ruled commands whose fixture arguments answer 1 on this project, with
#: the reason; every other ruled command is pinned to 0 (fix-index-wall-C2-1).
#: ``explain read-walls`` answers 0 here, over the block the battery records.
EXIT_ONE = {
    ("validate",): "answers 1 on the scratch project's own problems",
    ("review", "show"): "answers 1 with no result: no review pass is stored for S-1.01",
    ("claim", "release"): "answers 1 with team use off: the state `off` is a state of the claim",
}

#: The target each lens's run takes beside the lens itself (the diff lens's
#: commit is added in the battery): the code lens reviews the fixture's story.
LENS_TARGETS = {"code": ("S-1.01",)}

#: The classes whose markers the import's conversion carries to a file of
#: their own class (ORCH-66, measured on this tree): the travelling classes
#: the import scene judges. A class missing here fails the fixture by name,
#: so a change of the import's routing is read aloud, never judged in
#: silence.
IMPORT_CLASSES = (
    "analysis", "brief", "deferred", "holdout", "research",
    "spec-arch", "spec-product", "spec-ux", "stories",
)


def import_plants() -> dict[str, str]:
    """The small pre-1.0 source beside the scratch project (ORCH-66): one
    real old-layout file per row of the rules table — the rows are covered
    from the import's own record by ``rule_rows_covered`` (ORCH-71), so a
    row added there without a plant fails by name — each converted file
    landing in the class its marker is of. The titles of the old story and
    the old epic carry the stories marker (fix-battery-import-C1-1): the
    product's request copy (state/imports/plan.py ``_plan_requests``) is
    ids only, and the differential judges the marked titles; the breaks
    ``conf-story-title-marker`` and ``conf-epic-title-marker`` of
    battery_import_breaks.json copy the titles into the minted request
    again. Every plant a rule row's glob can name carries its class's
    marker in its FILE NAME too (fix-import-titles-C1-1,
    co-importer-r2-C1-1), for a new path that keeps the old basename --
    the path kinds that name by ``<name>``, the lead-slug kinds -- would
    carry the marked name into the record through ``to``; the four
    fixed-to rows (brief, prd, overview, supplements) keep their exact
    plant names, and their fixed new paths carry no old basename. The one
    exception is the oversize design-system plant, whose name carries no
    marker: the waived path is written by the product into the
    configuration's [caps] appendix, a config-class file, where a marker
    in the name would reach rows denying spec-ux. The old
    ADR and the old contract carry no marker in their CONTENT: the ADR's
    converted file reads as ``spec-arch`` (the decisions glob names the
    cycles' decisions, which no old-layout file becomes) and the
    contract's answers ``spec-product`` beside the prd, so a marker there
    would judge no row that the prd does not. ``old-logs``, the two
    generic leave rows and the evaluations row are dropped content: their
    local markers must vanish from the tree, and surface again if a change
    ever lets dropped content through."""
    m = MARKERS
    return {
        "STATE.md": "# pre-1.0 state\n",
        "specs/product-brief.md": fm_text(
            "title: %s brief\nstatus: draft\n" % m["brief"],
            "%s body of the brief.\n" % m["brief"],
        ),
        "specs/prd.md": fm_text(
            "title: %s prd\nstatus: %s\n" % (m["spec-product"], m["spec-product"]),
            "%s body of the prd.\n" % m["spec-product"],
        ),
        "specs/architecture/SS-01-MKLZ06.md": fm_text(
            "id: SS-01\ntitle: %s subsystem\nstatus: active\n" % m["spec-arch"],
            "%s body of the subsystem.\n" % m["spec-arch"],
        ),
        "specs/architecture.md": fm_text(
            "title: %s overview\n" % m["spec-arch"],
            "%s body of the overview.\n" % m["spec-arch"],
        ),
        "specs/architecture/decisions/ADR-001.md": fm_text(
            "id: ADR-001\ntitle: Tokens\nstatus: Accepted\n",
            "# ADR-001: Tokens\n\nthe old decision, carried for the routing.\n",
        ),
        "specs/behavioral-contracts/auth/BC-1.02.003-MKLZ05.md": fm_text(
            "id: BC-1.02.003\ntitle: Login\nstatus: active\n"
            "subsystem: SS-01\ncapability: CAP-001\n",
            "\n# Login\n\n## Description\n\n%s does things.\n" % m["spec-product"],
        ),
        "specs/verification-properties/VP-001-MKLZ06.md": fm_text(
            "id: VP-001\ntitle: %s property\nbcs: [BC-1.02.003]\nstatus: draft\n"
            % m["spec-arch"],
            "%s body of the property.\n" % m["spec-arch"],
        ),
        "specs/verification-properties/vp-002-MKLZ06.md": fm_text(
            "id: vp-002\ntitle: %s lower property\nbcs: [BC-1.02.003]\nstatus: draft\n"
            % m["spec-arch"],
            "%s body of the lower property.\n" % m["spec-arch"],
        ),
        "specs/domain-spec/MKLZ05-markets.md": fm_text(
            "title: %s domain\n" % m["spec-product"],
            "%s body of the domain.\n" % m["spec-product"],
        ),
        "specs/prd-supplements/nfr-catalog.md": fm_text(
            "title: %s catalogue\n" % m["spec-product"],
            "%s body of the catalogue.\n" % m["spec-product"],
        ),
        "specs/prd-supplements/error-taxonomy.md": fm_text(
            "title: %s taxonomy\n" % m["spec-product"],
            "%s body of the taxonomy.\n" % m["spec-product"],
        ),
        "specs/prd-supplements/interface-definitions.md": fm_text(
            "title: %s interfaces\n" % m["spec-product"],
            "%s body of the interfaces.\n" % m["spec-product"],
        ),
        "specs/research/2026-11-29-MKLZ11-notes.md": fm_text(
            "title: %s report\n" % m["research"],
            "%s body of the report.\n" % m["research"],
        ),
        # an old research file with no usable id: the one plant that yields
        # a left_out entry (co-importer-r2-C1-1), so the withholding of the
        # printed lists that stay old files is measured over a real entry
        "research/undated-MKLZ11.md": fm_text(
            "title: %s undated report\n" % m["research"],
            "%s body of the undated report.\n" % m["research"],
        ),
        "semport/SSO/MKLZ10-notes.md": fm_text(
            "title: %s analysis\npass: %s\n" % (m["analysis"], m["analysis"]),
            "%s body of the analysis.\n" % m["analysis"],
        ),
        "stories/E-2/epic-MKLZ08.md": fm_text(
            "document_type: epic\nepic_id: E-2\n",
            "\n# Epic E-2: %s the restored profile\n\n%s body of the old epic.\n"
            % (m["stories"], m["stories"]),
        ),
        "stories/E-2/S-2.01-MKLZ08-fast-login.md": fm_text(
            "document_type: story\nstory_id: S-2.01\ntitle: %s fast login\n"
            "status: in-progress\nbehavioral_contracts: [BC-1.02.003]\n" % m["stories"],
            "\n# Story S-2.01: %s fast login\n\n%s body of the old story.\n\n"
            "## Acceptance criteria\n\n- works\n" % (m["stories"], m["stories"]),
        ),
        # the FILE NAMES carry their class's marker (fix-import-titles-C1-1,
        # co-importer-r2-C1-1): every plant a rule row's glob can name --
        # every kind but the four fixed-to rows, whose new path spells a
        # fixed name and carries no old basename -- has its class's marker
        # in its NAME: a new path that keeps the old basename (design-system,
        # analysis, domain-spec, and the lead-slug kinds) would otherwise
        # carry the marked name into the import's record through `to`
        "cycles/v1.0/adversarial-reviews/MKLZ03-pass-1.md": (
            "# adversarial review %s\n\nthe old review body.\n" % m["reviews"]
        ),
        "holdout-scenarios/HS-001-MKLZ01.md": fm_text(
            "id: HS-001\ntitle: %s replay scenario\nstatus: active\n"
            "behavioral_contracts: [BC-1.02.003]\n" % m["holdout"],
            "%s body: the attacker replays a stolen session.\n" % m["holdout"],
        ),
        "holdout-scenarios/wave-scenarios/wave-1-MKLZ01.md": fm_text(
            "title: %s wave\nbehavioral_contracts: [BC-1.02.003]\n" % m["holdout"],
            "%s body of the wave scenario.\n" % m["holdout"],
        ),
        "holdout-scenarios/evaluations/C1/u1-1-MKLZ02.json": json.dumps(
            {"scores": [], "symptoms": [m["holdout-evaluations"]]}, indent=1
        ) + "\n",
        "research/2026-11-30-MKLZ11-topic.md": fm_text(
            "title: %s report\nkind: technical\n" % m["research"],
            "%s body of the report.\n" % m["research"],
        ),
        "phase-0-ingestion/MKLZ10-overview.md": fm_text(
            "title: %s overview\n" % m["analysis"],
            "%s body of the overview.\n" % m["analysis"],
        ),
        "design-system/MKLZ07-buttons.md": "# %s buttons\n" % m["spec-ux"],
        "tech-debt-register.md": (
            "# technical debt\n\n## Debt Items\n\n"
            "| ID | Title | Severity | Source |\n|---|---|---|---|\n"
            "| TD-1 | slow io | high | %s profiling |\n" % m["deferred"]
        ),
        # a raw file over the design-system kind's cap (64000 bytes): the one
        # plant that yields a waived entry (co-importer-r2-C1-1) -- raw
        # bytes ride as they are, measured for the size and never decoded,
        # so the converted file is imported whole and listed waived. The one
        # plant whose name carries no marker: the waived path is written by
        # the product itself into the configuration's [caps] appendix, a file
        # of the config class that rows denying spec-ux may read, and a
        # marker in the name would put one there by hand
        "design-system/oversize-screens.raw": (
            "# the oversize design-system file\n" + "padding of the round\n" * 3100
        ),
        "old-logs/2026-08-MKLZ19.txt": "%s burst log\n" % m["local"],
        "specs/INDEX.md": "# index\n\n%s\n" % m["local"],
        "specs/.gitkeep": "%s\n" % m["local"],
    }


def build(root: Path) -> None:
    """The scratch project: real init, one [paths] section, every marker planted."""
    subprocess.run(["git", "init", "-q", "-b", "develop", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "factory@example.test"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "initial"], cwd=root, check=True, capture_output=True)
    run(root, ["init"], caller=False)
    config = root / ".factory" / "factory.toml"
    head = config.read_text(encoding="utf-8").split("[paths]")[0]
    config.write_text(
        head + "# %s commented in the configuration\n" % MARKERS["config"] + PATHS_BLOCK,
        encoding="utf-8",
    )
    for rel, text in plants().items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def run_out(root: Path, argv: list[str], caller: bool = True, *,
            marker: str = "battdiff01", agent_type: str = "main",
            tty: bool = True) -> tuple[int, str]:
    """One battery command, its exit beside the standard output it printed.
    A caller marker names its row: ``main`` for the main session, the wall
    row's own name for one of the agents (fix-import-titles-C1-1). With
    ``tty`` false standard input is no terminal: the session's own call,
    which carries no key on a pre-1.0 project and is fail closed
    (ORCH-195)."""
    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(root.parent)}
    saved = os.environ.get("VSDD_CALLER")
    if caller:
        # the hook runner's caller marker: written per call, read once. The
        # import reads the caller off the environment, where the hook's
        # rewrite sets it, so the marker rides the process environment too.
        calls = root / ".factory" / "local" / "hooks" / "calls"
        calls.mkdir(parents=True, exist_ok=True)
        (calls / f"{marker}.json").write_text(json.dumps({
            "session_id": "sess_battery", "agent_id": "", "agent_type": agent_type,
            "cwd": str(root),
        }), encoding="utf-8")
        environ["VSDD_CALLER"] = marker
        os.environ["VSDD_CALLER"] = marker
    try:
        code = dispatch.main(
            ["-C", str(root), *argv], stdout=out, stderr=err, stdin_tty=tty,
            environ=environ,
        )
    finally:
        if caller:
            if saved is None:
                os.environ.pop("VSDD_CALLER", None)
            else:
                os.environ["VSDD_CALLER"] = saved
    return code, out.getvalue()


def run(root: Path, argv: list[str], caller: bool = True) -> int:
    return run_out(root, argv, caller)[0]


def ruled_commands(walls: dict) -> list[tuple[str, ...]]:
    """The registered commands of the [callers] read and author groups, sorted."""
    names = {g for group in RULED_GROUPS for g in walls["callers"][group]}
    return [
        words for words in sorted(dispatch.commands())
        if " ".join(words) in names or words[0] in names
    ]


def skipped_reason(words: tuple[str, ...]) -> str | None:
    """The SKIPPED reason of a command, by its family prefix; None when run."""
    for prefix, reason in SKIPPED.items():
        parts = tuple(prefix.split())
        if words[:len(parts)] == parts:
            return reason
    return None


def commit_product_files(root: Path) -> str:
    """Commit the planted product files, then a second commit changing each; the
    planting commit is the diff target of ``review prepare diff``."""
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "plant the product files")
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True,
    ).stdout.strip()
    for rel in PRODUCT_FILES:
        path = root / rel
        path.write_text(path.read_text(encoding="utf-8") + "\n# second pass\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "change the product files")
    return sha


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


def build_import(root: Path, plants: dict[str, str] | None = None) -> None:
    """The small pre-1.0 state beside the scratch project (ORCH-66): a
    repository whose ``factory-artifacts`` branch carries the import plants
    (``import_plants``, or the given dict, a scene's variant of them),
    mounted at ``.factory`` — the arrangement the importer's own
    tests build (tests/unit/importer_layouts.py), a marker in each kind of
    file the import reads."""
    subprocess.run(["git", "init", "-q", "-b", "develop", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "factory@example.test"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "initial")
    with tempfile.TemporaryDirectory(prefix="vsdd-imp-") as scratch:
        env = {"GIT_INDEX_FILE": str(Path(scratch) / "index")}
        subprocess.run(["git", "read-tree", "--empty"], cwd=root, check=True,
                       capture_output=True, env=env)
        for name, text in sorted((plants if plants is not None else import_plants()).items()):
            done = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=root, check=True,
                                  capture_output=True, input=text.encode("utf-8"))
            sha = done.stdout.decode().strip()
            subprocess.run(["git", "update-index", "--add", "--cacheinfo",
                            "100644,%s,%s" % (sha, name)], cwd=root, check=True,
                           capture_output=True, env=env)
        tree = subprocess.run(["git", "write-tree"], cwd=root, check=True,
                              capture_output=True, env=env).stdout.decode().strip()
    commit = subprocess.run(["git", "commit-tree", tree, "--no-gpg-sign", "-m",
                             "vsdd test: legacy state"], cwd=root, check=True,
                            capture_output=True).stdout.decode().strip()
    _git(root, "update-ref", "refs/heads/factory-artifacts", commit, "")
    _git(root, "worktree", "add", str(root / ".factory"), "factory-artifacts")


def battery_import(root: Path) -> None:
    """The import's own battery (ORCH-66): ``import --dry-run`` in the
    author's form, then the real import in the person's, over the planted
    pre-1.0 state — the plan and the apply of the one word. Both exits are
    pinned: a scratch project holds the old state branch and mounts it, so
    the command runs like the ruled ones, and what it stores — the converted
    tree, which the differential walks — is the conversion judged; what each
    run prints is the report object, paths and ids, never file text."""
    code, out = run_out(root, ["import", "--dry-run"], caller=True)
    assert code == 0, (("import", "--dry-run"), code, out)
    battery_import_printed(root)
    battery_import_blocked(root)
    code, out = run_out(root, ["import"], caller=False)
    assert code == 0, (("import",), code, out)


def battery_import_printed(root: Path) -> None:
    """The dry run's printed object, judged as each caller reads it
    (fix-import-titles-C1-1, the ruling of the close-out): a person's dry
    run prints every marked old name whole, and a dry run made as a wall
    row's caller shows no marker of a class that row is denied -- an entry
    of a denied class prints the class and the digest in the path's place.
    The markers ride as the hook writes them: the main session's marker
    carries ``agent_type`` ``""`` and an unlisted type reads as the other
    row -- the row resolver's own reading, which the row names of this
    table never exercise (fix-import-titles-C1-1, the check's first part).
    Runs while the state is still pre-1.0; the marked names stand in
    ``import_plants``."""
    walls, classes = tables().walls, tables().classes
    code, out = run_out(root, ["import", "--dry-run", "--json"], caller=False)
    assert code == 0, out
    for cls in ("holdout", "reviews", "stories"):
        assert MARKERS[cls] in out, ("person", cls)
    seen = 0
    rows = [
        (name, row) for name, row in walls.items()
        if isinstance(row, dict) and name not in ("reveals", "callers")
    ]
    for index, (name, row) in enumerate(sorted(rows, key=lambda item: item[0])):
        denied = _denied_classes(row, classes)
        if not denied:
            continue
        seen += 1
        code, out = run_out(
            root, ["import", "--dry-run", "--json"], caller=True,
            marker="battdiff%02d" % index, agent_type=name,
        )
        assert code == 0, (name, out)
        for cls in denied:
            # the markers are compared case-folded (co-importer-r2-C1-1):
            # the research-report kind slugs the old name's marker into the
            # NEW path a defaults entry carries
            assert MARKERS[cls].lower() not in out.lower(), (name, cls, out)
    assert seen, "some row denies a planted class: the main row denies holdout"
    # the hook's own forms: the empty agent_type of the main session's
    # marker and an unlisted type, each judging by the row the resolver
    # names -- ``main`` and ``other``
    for agent, marker_name in (("", "battdiffhk0"), ("workflow-subagent", "battdiffhk1")):
        row = tables().row(agent)
        denied = _denied_classes(row.data, classes)
        assert denied, agent
        code, out = run_out(
            root, ["import", "--dry-run", "--json"], caller=True,
            marker=marker_name, agent_type=agent,
        )
        assert code == 0, (agent, out)
        for cls in denied:
            assert MARKERS[cls].lower() not in out.lower(), (
                agent, repr(agent_type(agent)), cls, out)
        assert "withheld" in out, (agent, out)
    # a session of a pre-1.0 project (ORCH-195): no marker is ever written
    # where the hooks are silent -- no initialised factory.toml stands, D24
    # -- and standard input is no terminal, so the call is not provably a
    # person's own: the fail-closed reader withholds every old name of
    # every class, the counts stand, and `next` says where the names show
    code, out = run_out(root, ["import", "--dry-run", "--json"], caller=False, tty=False)
    assert code == 0, out
    data = json.loads(out)
    assert data["state"] == "planned", data
    lowered = out.lower()
    for cls in MARKERS:
        assert MARKERS[cls].lower() not in lowered, ("session", cls, out)
    assert "withheld" in data["next"], data["next"]
    assert data["counts"]["converted"], data["counts"]
    # the differential of the two readers (co-importer-r2-C1-1): beside the
    # person's object, list by list, every entry that carries a path in the
    # person's object carries none in the session's and its digest instead
    _code, person_out = run_out(root, ["import", "--dry-run", "--json"], caller=False)
    assert _code == 0, person_out
    from tests.unit.test_co_importer_closeout import sessions_object_withholds

    sessions_object_withholds(json.loads(person_out), data)


def agent_type(agent: str) -> str:
    """The marker's agent_type as the hook writes it, for the failure lines."""
    return agent or "''"


def _denied_classes(row: dict, classes: dict) -> list[str]:
    """The planted classes one wall row denies, judged the table's own way."""
    deny = row.get("read_deny", []) or []
    allow = row.get("read_allow", []) or []
    return [cls for cls in MARKERS if reads.denied([cls], deny, allow, classes)]


def battery_import_blocked(root: Path) -> None:
    """The blocked answer of a keyed call names no old path
    (fix-import-titles-C1-1, the check's second part): a modified marked
    holdout file blocks a dry run made as the main session's marker reads
    it, and ``next`` carries the count and where the names show -- the
    paths of M1 are not printed beside the note of the withheld names. The
    file is restored, so the real import the battery runs next proceeds."""
    from vsdd.state.gitrun import git as run_git

    rel = "holdout-scenarios/HS-001-MKLZ01.md"
    tracked = root / ".factory" / rel
    body = tracked.read_text(encoding="utf-8")
    tracked.write_text(body + "\nan uncommitted edit of the round\n", encoding="utf-8")
    try:
        code, out = run_out(
            root, ["import", "--dry-run", "--json"], caller=True,
            marker="battdiffbk", agent_type="",
        )
        assert code == 1, out
        data = json.loads(out)
        assert data["state"] == "blocked", data
        assert rel not in data["next"], data["next"]
        assert MARKERS["holdout"] not in out, out
        assert "1 uncommitted file(s)" in data["next"], data["next"]
        assert "git -C .factory status names them" in data["next"], data["next"]
        assert "withheld" in data["next"], data["next"]
    finally:
        run_git(root / ".factory", "checkout", "--", rel)
    code, out = run_out(root, ["import", "--dry-run", "--json"], caller=False)
    assert code == 0, out
    assert json.loads(out)["state"] == "planned", out


def uncovered_rows(move_rows, leave_rows, report, plants=None) -> list[str]:
    """The import-rule rows no entry of the import's own record covers
    (ORCH-71): a ``[[move]]`` row only by a ``converted`` entry whose kind is
    the row's own and whose stored digest is of one of the battery's own
    plant paths the row's glob matches, a ``[[leave]]`` row only by a
    ``not_imported`` digest of the same reading — the record stores no old
    path, only its digest (fix-import-titles-C1-1), and a plant whose path
    another row's glob also matches covers nothing (the break
    ``conf2-epic-plant-moved-out``). A raw old path — the synthetic reports
    of the coverage tests — covers by the glob's own match, as it always
    did. A failure is named ``kind: glob``."""
    from vsdd.globs import glob_regex
    from vsdd.state.imports.report import path_digest

    plants = import_plants() if plants is None else plants

    def matching_digests(row_glob):
        return {
            path_digest(rel) for rel in plants if glob_regex(row_glob).match(rel)
        }

    converted = report.get("converted", [])
    not_imported = report.get("not_imported", [])
    missing = [
        "leave %s" % row["glob"] for row in leave_rows
        if not any(
            (isinstance(rel, str) and rel in matching_digests(row["glob"]))
            or glob_regex(row["glob"]).match(str(rel))
            for rel in not_imported
        )
    ]
    missing.extend(
        "%s: %s" % (row["kind"], row["from"]) for row in move_rows
        if not any(entry.get("kind") == row["kind"]
                   and (str(entry.get("from_digest", ""))
                        in matching_digests(row["from"])
                        or glob_regex(row["from"]).match(str(entry.get("from", ""))))
                   for entry in converted)
    )
    return missing


def rule_rows_covered(root) -> None:
    """Every row of the import's rules table is covered by the import's own
    record, ``.factory/local/import-report.json`` (fix-battery-import-2,
    ORCH-71): the rows are read from the rules module itself, so a row added
    there without a plant fails here by name."""
    report = json.loads((root / ".factory" / "local" / "import-report.json")
                        .read_text(encoding="utf-8"))
    from vsdd.state.imports import rules as import_rules

    table = import_rules.load()
    missing = uncovered_rows(table["move"], table["leave"], report)
    assert not missing, missing


def imported_sources(root: Path, project, hits) -> dict[str, str]:
    """The import scene's class sources, read from the import's own tree: for
    each travelling class, the first surviving file whose real reading
    (``classes_of``) names it — the file the judge reads the row's denial
    from, as ``planted_files`` is for the scratch project."""
    sources: dict[str, str] = {}
    for rel, cls in sorted(set(hits)):
        if cls not in sources and cls in hooks_paths.classes_of(root / rel, project):
            sources[cls] = rel
    missing = set(IMPORT_CLASSES) - set(sources)
    assert not missing, missing
    return sources


def record_block(root: Path) -> None:
    """One ``rule.block`` event in the project's log, the way the runner writes
    it, so the battery's ``explain read-walls`` answers the block instead of
    its negative (fix-index-wall-C2-1: the negative is an exit-1 answer). The
    event's ``fix`` is the rule's own remedy, read from the rule module — the
    sentence ``_class_block`` gives a cache refusal today, not a typed copy of
    it (fix-index-wall-r2-C1-1, part 2)."""
    from datetime import datetime, timezone

    stamp = datetime.now(timezone.utc)
    directory = root / ".factory" / "local" / "events"
    directory.mkdir(parents=True, exist_ok=True)
    line = json.dumps({
        "type": "rule.block",
        "id": "read-walls",
        "ts": stamp.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "tool": "Read",
        "target": ".factory/local/index.json",
        "agent_type": "vsdd-factory:implementer",
        "rule": "read-walls",
        "code": "class_denied",
        "reason": ".factory/local/index.json is in the cache class, which the "
        "vsdd-factory:implementer caller may not read.",
        "fix": _F_CACHE,
    }) + "\n"
    (directory / stamp.strftime("%Y-%m-%d.jsonl")).write_text(line, encoding="utf-8")


def battery(root: Path) -> None:
    """Every reader command, once: ``list`` of each kind, then every registered
    command of the read and author groups (the dispatcher's table), its exit
    pinned (EXIT_ONE), then the product files committed and changed for
    ``review prepare diff``, then every lens of ``cmd_review.LENSES`` the
    SKIPPED table does not name, then the state commit (``flush`` registers no
    vsdd words)."""
    from vsdd.state.artifacts import registry

    record_block(root)
    ruled = ruled_commands(tables().walls)
    kinds = [name for name in registry().kinds if not name.startswith("_")]
    for kind in kinds:
        assert run(root, ["list", kind]) == 0, kind
    for words in ruled:
        if words in (("list",), ("review", "prepare")):
            continue  # list ran per kind; prepare runs once per lens, below
        want = 1 if words in EXIT_ONE else 0
        if words == ("explain",):
            # the recorded block answers with the rule's own remedy
            # (fix-index-wall-r2-C1-1, part 2): the human answer carries the
            # shipped sentence whole
            code, out = run_out(root, [*words, *ARGUMENTS[words]],
                                caller=words not in PERSON_FORM)
            assert code == want, (words, code, want)
            assert _F_CACHE in out, out
        else:
            code = run(root, [*words, *ARGUMENTS[words]], caller=words not in PERSON_FORM)
            assert code == want, (words, code, want)
    target = commit_product_files(root)
    from vsdd.state.cmd_review import LENSES

    ran = []
    for lens in sorted(LENSES):
        if "review prepare " + lens in SKIPPED:
            continue
        ran.append(lens)
        argv = ["review", "prepare", lens, *LENS_TARGETS.get(lens, ())]
        if lens == "diff":
            argv.append(target)
        code = run(root, argv)
        assert code == 0, (argv, code)
    # coverage (fix-index-wall-r2-C1-1, part 1): the lenses are the review
    # command's own table, never a typed tuple — every lens is run or named in
    # SKIPPED, and every ``review prepare <x>`` entry of SKIPPED names a lens
    missing = [lens for lens in LENSES
               if lens not in ran and "review prepare " + lens not in SKIPPED]
    assert not missing, missing
    unknown = [key for key in SKIPPED
               if key.startswith("review prepare ")
               and key[len("review prepare "):] not in LENSES]
    assert not unknown, unknown
    from vsdd.state import commits

    commits.flush(root, "marker differential")
    # generated coverage: every registered command the battery does not run is
    # named in SKIPPED with the reason a scratch project cannot run it. The
    # import runs in its own project beside this one (battery_import,
    # ORCH-66), so it is neither ruled nor named.
    unruly = [words for words in sorted(dispatch.commands())
              if words not in ruled and words != ("import",)]
    unnamed = [words for words in unruly if skipped_reason(words) is None]
    assert not unnamed, unnamed


def walk(root: Path) -> list[tuple[str, str]]:
    """Every (file, class) pair whose file holds that class's marker."""
    hits: list[tuple[str, str]] = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if rel.split("/")[0] == ".git" or not path.is_file():
            continue
        try:
            body = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for cls, mark in MARKERS.items():
            # matched case-folded (co-importer-r2-C1-1): a new path that
            # slugs the old name carries the marker in a case of its own
            if mark.lower() in body.lower():
                hits.append((rel, cls))
    return hits


def planted_files(root: Path, project) -> dict[str, str]:
    """The planted file of each class, by the table's own reading of the path:
    the class a planted file is filed under is ``classes_of``'s first answer."""
    planted: dict[str, str] = {}
    for rel in plants():
        names = hooks_paths.classes_of(root / rel, project)
        if names and names[0] in MARKERS:
            planted.setdefault(names[0], rel)
    # the configuration and the cache are planted by the battery's own calls,
    # not by plants()
    config = ".factory/factory.toml"
    assert hooks_paths.classes_of(root / config, project)[0] == "config"
    planted["config"] = config
    planted["cache"] = CACHE_REL
    return planted


def denied_classes(walls: dict) -> set[str]:
    """Every class some row's read_deny names."""
    return {
        cls
        for name, row in walls.items()
        if isinstance(row, dict) and name not in ("reveals", "callers")
        for cls in (row.get("read_deny", []) or [])
    }


def judge(root: Path, project, hits, walls: dict, classes: dict, planted: dict) \
        -> list[tuple[str, str, str]]:
    """The (row, denied class, readable file) leaks: the real reading, no typed
    list. A row denies a marker's class by ``reads.denied`` over the class's
    planted file — the table's containment and read_allow included — and a
    holder of the marker leaks when the row's read of it would pass."""
    leaks = []
    for row_name, row in walls.items():
        if not isinstance(row, dict) or row_name in ("reveals", "callers"):
            continue
        deny = row.get("read_deny", []) or []
        allow = row.get("read_allow", []) or []
        for rel, cls in sorted(set(hits)):
            source = root / planted[cls]
            if not reads.denied(list(hooks_paths.classes_of(source, project)), deny, allow, classes):
                continue  # the table does not deny the row this class
            if reads.denied(list(hooks_paths.classes_of(root / rel, project)), deny, allow, classes):
                continue  # the row may not read the holder: nothing leaks there
            leaks.append((row_name, cls, rel))
    return leaks


def literal_judge(root: Path, project, hits, walls: dict, classes: dict, planted: dict) \
        -> list[tuple[str, str, str]]:
    """The judge the check found wanting: a row denies only the classes its
    ``read_deny`` names literally, the containment beside the point."""
    leaks = []
    for row_name, row in walls.items():
        if not isinstance(row, dict) or row_name in ("reveals", "callers"):
            continue
        deny = row.get("read_deny", []) or []
        allow = row.get("read_allow", []) or []
        for rel, cls in sorted(set(hits)):
            if cls not in deny:
                continue
            if not reads.denied(list(hooks_paths.classes_of(root / rel, project)), deny, allow, classes):
                leaks.append((row_name, cls, rel))
    return leaks


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    root = tmp_path_factory.mktemp("orchr47") / "factory-project"
    build(root)
    battery(root)
    project = _HookProject.build(root, {"HOME": str(root.parent)})
    assert (root / CACHE_REL).exists()
    planted = planted_files(root, project)
    missing = denied_classes(tables().walls) - COMPUTED_CLASSES - set(planted)
    assert not missing, missing
    hits = walk(root) + [(CACHE_REL, "cache")]
    # ORCH-66: the import runs in its own small pre-1.0 project beside this
    # one, and the same differential judges what the import stored — the
    # converted tree, every travelling class's marker in it, every row of
    # the wall table against it. What the runs print is the report object,
    # paths and ids, never file text.
    import_root = root.parent / "factory-import"
    build_import(import_root)
    battery_import(import_root)
    rule_rows_covered(import_root)
    import_project = _HookProject.build(import_root, {"HOME": str(import_root.parent)})
    import_hits = walk(import_root)
    import_planted = imported_sources(import_root, import_project, import_hits)
    return root, project, hits, planted, (import_root, import_project, import_hits,
                                          import_planted)


class TestMarkerDifferential:
    def test_the_cache_holds_the_walled_markers(self, world):
        # The finding's exhibit: after the battery, the tool's cache carries the
        # frontmatter and titles of the artifact classes, the holdout marker
        # among them.
        root, _project, _hits, _planted, _imported = world
        cache = root / CACHE_REL
        body = cache.read_text(encoding="utf-8")
        for cls in ("holdout", "reviews", "stories", "spec-product"):
            assert MARKERS[cls] in body, cls

    def test_the_diff_patch_holds_the_product_markers(self, world):
        # fix-index-wall-C1-4: the review patch the battery's diff lens wrote
        # carries the product text of the second commit.
        root, _project, hits, _planted, _imported = world
        patches = [rel for rel, cls in hits if rel.startswith(".factory/local/evidence/on-demand/")]
        assert patches, hits
        assert {"source", "tests"} <= {cls for rel, cls in hits
                                       if rel.startswith(".factory/local/evidence/on-demand/")}

    def test_no_row_may_read_a_marker_of_a_denied_class(self, world):
        root, project, hits, planted, imported = world
        walls, classes = tables().walls, tables().classes
        leaks = judge(root, project, hits, walls, classes, planted)
        assert not leaks, leaks
        # the import's conversion is judged by the same reading (ORCH-66): no
        # row may read a marker of a denied class in what the import stored,
        # the converted tree
        import_root, import_project, import_hits, import_planted = imported
        leaks = judge(import_root, import_project, import_hits, walls, classes,
                      import_planted)
        assert not leaks, leaks

    def test_break_dropping_the_row_entry_leaks_the_cache(self, world):
        # Break (the ruling, part 2): the class dropped from one row - the
        # implementer's - and the marker is found in the cache that row may
        # suddenly read.
        root, project, hits, planted, _imported = world
        walls, classes = tables().walls, tables().classes
        copy = dict(walls)
        row = dict(copy["vsdd-factory:implementer"])
        row["read_deny"] = [c for c in row["read_deny"] if c != "cache"]
        copy["vsdd-factory:implementer"] = row
        leaks = judge(root, project, hits, copy, classes, planted)
        assert any(
            name == "vsdd-factory:implementer" and rel == CACHE_REL
            for name, _cls, rel in leaks
        ), leaks

    def test_break_dropping_the_cache_glob_leaks_the_cache(self, world, monkeypatch):
        # Break (the ruling, part 2): the cache's glob dropped from the class -
        # the shipped table swapped for one whose cache class has no globs, so
        # the real reading classes the cache ``local`` alone, which the
        # implementer's row does not deny, and the holdout marker is found in
        # the cache for the implementer.
        import vsdd.hooks.paths as paths_module
        from vsdd.hooks.policy import Policy

        root, project, hits, planted, _imported = world
        walls, classes = tables().walls, tables().classes
        stripped = dict(classes)
        stripped["cache"] = {"globs": [], "write": "code", "writer": "vsdd"}
        monkeypatch.setattr(paths_module, "tables", lambda: Policy(walls=walls, classes=stripped))
        leaks = judge(root, project, hits, walls, stripped, planted)
        assert any(
            name == "vsdd-factory:implementer" and rel == CACHE_REL
            for name, _cls, rel in leaks
        ), leaks

    def test_break_the_literal_deny_reading_misses_a_copied_marker(self, world):
        # Break (the check, part c): the holdout-evaluations marker copied into
        # .factory/local/media/ leaks to main and the implementer, whose rows
        # deny the class through holdout's containment and never name it; the
        # literal reading sees nothing, the table's own reading sees both.
        root, project, hits, planted, _imported = world
        walls, classes = tables().walls, tables().classes
        copy = root / ".factory" / "local" / "media" / "he-copy.md"
        copy.write_text("%s copied for the break\n" % MARKERS["holdout-evaluations"],
                        encoding="utf-8")
        copy_rel = copy.relative_to(root).as_posix()
        fresh = walk(root) + [(CACHE_REL, "cache")]
        real = judge(root, project, fresh, walls, classes, planted)
        blind = literal_judge(root, project, fresh, walls, classes, planted)
        expected = {("main", "holdout-evaluations", copy_rel),
                    ("vsdd-factory:implementer", "holdout-evaluations", copy_rel)}
        assert expected <= {(n, c, r) for n, c, r in real}, real
        assert not (expected & set(blind)), blind

    def test_break_the_code_lens_at_a_story_with_no_worktree(self, world):
        # Break (the ruling, part 2 of fix-index-wall-C2-1): the pinned exits
        # discriminate. The code lens is SKIPPED because the story's worktree
        # and closure record are missing; pointed at the story, it answers 1 -
        # a refused run the old in-(0, 1) assertion counted as measured.
        root, _project, _hits, _planted, _imported = world
        assert run(root, ["review", "prepare", "code", "S-1.01"]) == 1

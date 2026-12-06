"""``vsdd validate`` over every artifact kind, the formats, the flat
frontmatter, the register limits and the items (tests 10 to 18).

``SAMPLES`` holds one valid file per kind, as strings; nothing is read from a
fixture file. Every command test runs ``bin/vsdd`` in this environment: a
refusal test first runs the same input accepted.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from ._repo import make_project
from vsdd.policy import load as load_policy

BIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"

DOMAIN_BODY = "## CAP-001: Ingestion\n\nThe system ingests measurements.\n"

SAMPLES = {
    "brief": (
        ".factory/specs/product/brief.md",
        "---\ntitle: The brief\nstatus: draft\n---\n\nWhat the buyer is buying.\n",
    ),
    "prd": (
        ".factory/specs/product/prd.md",
        "---\ntitle: Requirements\nstatus: draft\n---\n\nGoals and scope.\n",
    ),
    "domain-spec": (
        ".factory/specs/product/domain/capabilities.md",
        f"---\ntitle: Capabilities\n---\n\n{DOMAIN_BODY}",
    ),
    "supplement": (
        ".factory/specs/product/supplements/nfr.md",
        "---\ntitle: Supplements\n---\n\n## NFR-001: Latency\n\nUnder ten milliseconds.\n",
    ),
    "architecture-overview": (
        ".factory/specs/architecture/overview.md",
        "---\ntitle: Architecture\n---\n\nThree services.\n",
    ),
    "subsystem": (
        ".factory/specs/architecture/SS-01.md",
        "---\nid: \"SS-01\"\ntitle: Ingest\nstatus: active\ndepends_on: []\n---\n\nThe ingest service.\n",
    ),
    "module-map": (
        ".factory/specs/architecture/modules.toml",
        "[[module]]\nname = \"ingest\"\npaths = [\"src/ingest\"]\nsubsystem = \"SS-01\"\ncriticality = \"high\"\npure = false\n",
    ),
    "project-conventions": (
        ".factory/specs/architecture/conventions.md",
        "---\ntitle: Conventions\n---\n\nHow code is written.\n",
    ),
    "review-rules": (
        ".factory/specs/architecture/review-rules.md",
        "---\ntitle: Review rules\n---\n\nWhat reviewers check.\n",
    ),
    "adr": (
        ".factory/specs/architecture/decisions/ADR-001.md",
        "---\nid: \"ADR-001\"\ntitle: One service\nstatus: proposed\nsubsystems: [SS-01]\n---\n\nThe decision.\n",
    ),
    "verification-property": (
        ".factory/specs/architecture/properties/VP-001.md",
        "---\nid: \"VP-001\"\ntitle: Fresh\nstatus: draft\ncontracts: [BC-2.03.001]\nmethod: unit\nmodule: ingest\n---\n\nFreshness holds.\n",
    ),
    "toolchain": (
        ".factory/specs/architecture/toolchain.toml",
        "[commands]\nbuild = \"make\"\ntest = \"make test\"\n"
        "test_report = \"junit:build/junit.xml\"\n"
        "[paths]\ntests = [\"tests/**\"]\nsource = [\"src\"]\n"
        "manifests = [\"pyproject.toml\"]\n",
    ),
    "assessment": (
        ".factory/specs/architecture/assessments/verification.md",
        "---\ntitle: Verification\nkind: verification\ncycle: c1\n---\n\nThe strategy.\n",
    ),
    "dependencies": (
        ".factory/specs/architecture/dependencies.toml",
        "# The approved dependencies.\n",
    ),
    "ux-overview": (
        ".factory/specs/ux/overview.md",
        "---\nid: \"UX-1\"\ntitle: Overview\nstatus: active\n---\n\nThe interface.\n",
    ),
    "screen": (
        ".factory/specs/ux/screens/SCR-001.md",
        "---\nid: \"SCR-001\"\ntitle: Console\nstatus: active\n---\n\nThe console screen.\n",
    ),
    "flow": (
        ".factory/specs/ux/flows/FLOW-001.md",
        "---\nid: \"FLOW-001\"\ntitle: Sign-in\nstatus: active\nscreens: [SCR-001]\n---\n\nSign in and land.\n",
    ),
    "design-system": (
        ".factory/specs/ux/design-system/tokens.css",
        ":root { --ink: #111; }\n",
    ),
    "asset": (".factory/specs/product/assets/diagram.png", b"\x89PNG\r\n\x1a\nbytes"),
    "epic": (
        ".factory/stories/E-7/epic.md",
        "---\nid: \"E-7\"\ntitle: Ingestion\ncycle: c1\ncapabilities: [CAP-001]\nstatus: open\n---\n\nThe epic delivers ingestion.\n",
    ),
    "holdout-scenario": (
        ".factory/holdout/HS-001.md",
        "---\nid: \"HS-001\"\ntitle: Fresh ingest\nstatus: active\ncontracts: [BC-2.03.001]\ncategory: behaviour\nmust_pass: true\n---\n\nIngest keeps freshness.\n",
    ),
    "review-report": (
        ".factory/reviews/2026-11-25-adversarial-1.md",
        "---\ncommit: abc1234\n---\n\nWhat the review found.\n",
    ),
    "holdout-evaluation": (
        ".factory/holdout/evaluations/c1/u-1.json",
        json.dumps(
            {
                "commit": "abc1234",
                "seed": 7,
                "scores": {},
                "symptoms": [],
                "walled_findings": [],
            }
        )
        + "\n",
    ),
    "demo-evidence": (
        ".factory/demo/c1/s-7-01/AC-1.txt",
        "The transcript of the demonstration.\n",
    ),
    "analysis": (
        ".factory/analysis/codebase/auth.md",
        "---\ntitle: Auth analysis\npass: 1\n---\n\nWhat the analyzer found.\n",
    ),
    "research-report": (
        ".factory/research/2026-11-25-market.md",
        "---\ntitle: Market\nkind: market\nquestion: Who else?\n---\n\nWhat the research found.\n",
    ),
    "spike-ledger-entry": (
        ".factory/spikes/SP-001.md",
        "---\nid: \"SP-001\"\nquestion: Does it scale?\nasker: planner\nrun: \"\"\nref: \"\"\nopened: 2026-11-25\nminutes: 5\nverdict: answered\nmethod: measurement\n---\n\nIt scales to ten.\n",
    ),
    "idea": (
        ".factory/ideas/ID-001.md",
        "---\nid: \"ID-001\"\ntitle: Faster ingest\nstatus: proposed\nscore: \"\"\ndecided: \"\"\n---\n\nA summary.\n",
    ),
    "deferred-item": (
        ".factory/deferred/swap-format.md",
        "---\ntitle: Swap the format\ntarget: unscheduled\nsource: \"\"\nseverity: \"\"\ndecided: 2026-11-25\n---\n\nWhat is deferred.\n",
    ),
    "change-request": (
        ".factory/requests/CR-001.md",
        "---\nid: \"CR-001\"\ntitle: More ingest\nstatus: queued\nreceived: 2026-11-25\ncycle: \"\"\namendment: false\n---\n\nThe request as given.\n",
    ),
    "contract": (
        ".factory/specs/product/contracts/2.03/BC-2.03.001.md",
        "---\nid: \"BC-2.03.001\"\ntitle: Ingest one\nstatus: draft\nsubsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n\n## Behavior\n\nIt ingests.\n\n## Preconditions\n\nOne is present.\n\n## Postconditions\n\nFresh.\n\n## Invariants\n\nAlways.\n\n## Edge cases\n\nTwo at once.\n\n## Test vectors\n\nOne vector.\n",
    ),
    "story": (
        ".factory/stories/E-7/S-7.01.md",
        "---\nid: \"S-7.01\"\ntitle: Ingest one\nstatus: draft\ncycle: c1\nkind: feature\npriority: P0\ncriticality: high\ncontracts: [BC-2.03.001]\n---\n\n## Acceptance criteria\n\n### AC-1 (BC-2.03.001)\n\nIt ingests.\n",
    ),
    "flag": (
        ".factory/stories/flags/checkout-v2.md",
        "---\nid: \"checkout-v2\"\ntitle: New checkout\nstatus: active\ntype: boolean\ndefault: \"false\"\norigin: new\nstory: \"S-7.01\"\nlifetime: temporary\nremove_when: \"after:S-7.01\"\n---\n\nThe new checkout flow, behind its flag.\n",
    ),
}


def plant_samples(root: Path, kinds=()) -> list[str]:
    planted = []
    for kind, (rel, body) in SAMPLES.items():
        if kinds and kind not in kinds:
            continue
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        planted.append(rel)
    outside = root / ".factory/research/inputs/x/2026-11-25.json"
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_text("{\"source\": \"console\"}\n", encoding="utf-8")
    planted.append(outside.relative_to(root).as_posix())
    return planted


def vsdd(root: Path, *args: str):
    proc = subprocess.run(
        [str(BIN), "-C", str(root), *args], capture_output=True, text=True
    )
    return proc.returncode, proc.stdout, proc.stderr


def test_n10_samples_have_every_kind_and_validate(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds=set(SAMPLES) | {"contract", "story"})
    code, out, err = vsdd(root, "validate", "--json")
    assert code == 0, out + err
    payload = json.loads(out)
    assert payload["ok"] is True, payload
    assert payload["checked"] >= len(SAMPLES)
    kinds = {name for name, row in load_policy("artifacts").items() if isinstance(row, dict)}
    kinds -= {"story-kind", "_unknown", "item"}
    assert set(SAMPLES) == kinds, sorted(kinds ^ set(SAMPLES))
    # a name with a space and an accent validates too
    renamed = root / ".factory/specs/product/assets/my diagram – café.png"
    renamed.parent.mkdir(parents=True, exist_ok=True)
    renamed.write_bytes(b"\x89PNG bytes")
    code, out, err = vsdd(root, "validate")
    assert code == 0, out + err


def test_n11_flush_commits_the_samples(tmp_path):
    from vsdd.state.commits import flush

    root = make_project(tmp_path)
    plant_samples(root)
    result = flush(root, "test")
    assert result["state"] == "committed", result
    tracked = subprocess.run(
        ["git", "-C", str(root / ".factory"), "ls-files"], capture_output=True, text=True
    ).stdout.splitlines()
    tracked = [".factory/" + name for name in tracked]
    assert ".factory/research/inputs/x/2026-11-25.json" in tracked
    for kind, (rel, _body) in SAMPLES.items():
        if kind == "analysis":
            continue
        assert rel in tracked, (kind, rel)
    # ORCH-182's ruled guarantee, the fourth round's reading of this test
    # (the old assertion counted the analysis sample tracked after one
    # flush): a whole flush leaves an untracked file of a create-only class
    # whose writer is a workflow stage out of its commit when no done record
    # names it — the next survey's row sets it aside.
    analysis_rel = SAMPLES["analysis"][0]
    assert analysis_rel not in tracked, ("analysis", analysis_rel)
    assert (root / analysis_rel).is_file()

    # a done step record that names it, stored through the store's own
    # function, puts the file in the second whole flush's commit
    from vsdd.state import runs as runs_store
    from vsdd.state import steps as step_store

    run = runs_store.run_open(root, workflow="ingest", cycle="", session="sess-n11")
    record = {
        "step": {
            "run": run["id"],
            "name": "synthesize",
            "workflow": "ingest",
            "subject": "",
            "attempt": 1,
            "method": "tdd",
        },
        "status": "done",
        "summary": "the analyzer's finding stands",
        "head": "",
        "artifacts": [analysis_rel],
        "gates": [],
        "data": {},
    }
    step_store.store_step(root, record, "clerk", "")
    result = flush(root, "test")
    assert result["state"] == "committed", result
    tracked = subprocess.run(
        ["git", "-C", str(root / ".factory"), "ls-files"], capture_output=True, text=True
    ).stdout.splitlines()
    assert analysis_rel in [".factory/" + name for name in tracked], tracked


def test_n12_dependencies_cap(tmp_path):
    root = make_project(tmp_path)
    rel = ".factory/specs/architecture/dependencies.toml"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    pad = "# " + "x" * 60 + "\n"
    body16k = pad * 231  # 231 * 64 = 14,784 bytes
    path.write_text(body16k, encoding="utf-8")
    while path.stat().st_size < 16000 - 64:
        path.write_text(path.read_text() + pad, encoding="utf-8")
    assert path.stat().st_size <= 16000
    from vsdd.state import artifacts

    config = type("C", (), {"data": {}})()
    assert artifacts.check_text(rel, path.read_text(), config=config) == []
    over = path.read_text() + "# " + "x" * 200 + "\n"
    problems = artifacts.check_text(rel, over, config=config)
    assert any(p.code == "size_cap" for p in problems)


def test_n13_toml_and_json_parse(tmp_path):
    root = make_project(tmp_path)
    from vsdd.state import artifacts

    config = type("C", (), {"data": {}})()
    ok_toml = SAMPLES["toolchain"][1]
    assert artifacts.check_text(SAMPLES["toolchain"][0], ok_toml, config=config) == []
    bad = artifacts.check_text(SAMPLES["toolchain"][0], "[commands\nbroken =", config=config)
    assert any(p.code == "frontmatter_invalid" for p in bad)
    ok_json = SAMPLES["holdout-evaluation"][1]
    assert artifacts.check_text(SAMPLES["holdout-evaluation"][0], ok_json, config=config) == []
    bad_json = artifacts.check_text(
        SAMPLES["holdout-evaluation"][0], "{\"commit\": }", config=config
    )
    assert any(p.code == "frontmatter_invalid" for p in bad_json)


def test_n14_flat_frontmatter_limits(tmp_path):
    from vsdd.state import artifacts

    config = type("C", (), {"data": {}})()
    rel = SAMPLES["brief"][0]
    ok = "---\ntitle: " + "x" * 190 + "\nstatus: draft\n---\n\nBody.\n"
    assert len("title: " + "x" * 190) == 197  # the block line is under 200
    assert artifacts.check_text(rel, ok, config=config) == []
    exact = "---\ntitle: " + "x" * 193 + "\nstatus: draft\n---\n\nBody.\n"
    assert len("title: " + "x" * 193) == 200  # exactly 200 passes
    assert artifacts.check_text(rel, exact, config=config) == []
    long_title = "y" * 201
    long_line = f"---\ntitle: {long_title}\n---\n\nBody.\n"
    problems = artifacts.check_text(rel, long_line, config=config)
    assert any(p.code == "frontmatter_invalid" for p in problems)
    # a body line of 201 characters passes (the limit is the block's)
    long_body = "---\ntitle: The brief\nstatus: draft\n---\n\n" + "z" * 201 + "\n"
    assert artifacts.check_text(rel, long_body, config=config) == []
    nested = "---\ntitle: The brief\nstatus: draft\n  nested: map\n---\n\nBody.\n"
    problems = artifacts.check_text(rel, nested, config=config)
    assert any(p.code == "frontmatter_invalid" for p in problems)
    block_list = "---\ntitle: The brief\n- item\n---\n\nBody.\n"
    problems = artifacts.check_text(rel, block_list, config=config)
    assert any(p.code == "frontmatter_invalid" for p in problems)
    # a block list under a key the reader accepts and D6 refuses: only the
    # flat-frontmatter check turns it away (a widening finding: the earlier
    # case was refused by the reader already, so the D6 break passed unnoticed)
    under_key = (
        "---\nid: \"S-7.01\"\ntitle: Block\ncycle: c1\nkind: chore\npriority: P2\n"
        "criticality: low\ncontracts:\n  - BC-2.03.001\n---\n\n"
        "## Acceptance criteria\n\n### AC-1 (BC-2.03.001)\n\nIt holds.\n"
    )
    story_rel = SAMPLES["story"][0]
    problems = artifacts.check_text(story_rel, under_key, config=config)
    assert any(
        p.code == "frontmatter_invalid" and "flat" in p.message for p in problems
    ), problems
    # the same list unindented: the line STARTS with the dash, and only D6's
    # leading-dash clause refuses it (a widening finding: the indented case
    # was caught by the space clause, so the dash clause had no witness)
    dashed = (
        "---\nid: \"S-7.01\"\ntitle: Dash\ncycle: c1\nkind: chore\npriority: P2\n"
        "criticality: low\ncontracts:\n- BC-2.03.001\n---\n\n"
        "## Acceptance criteria\n\n### AC-1 (BC-2.03.001)\n\nIt holds.\n"
    )
    problems = artifacts.check_text(story_rel, dashed, config=config)
    assert any(
        p.code == "frontmatter_invalid" and "flat" in p.message for p in problems
    ), problems
    # a code-written kind with a string frontmatter cell is exempt
    toml_body = "# " + "z" * 250 + "\n"
    assert artifacts.check_text(SAMPLES["toolchain"][0], toml_body, config=config) == []


def test_n15_dangling_references(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"subsystem", "domain-spec"})
    from vsdd.state import artifacts

    config = type("C", (), {"data": {}})()
    rel = ".factory/specs/product/contracts/2.03/BC-2.03.002.md"
    present = (
        "---\nid: \"BC-2.03.002\"\ntitle: Ingest two\nstatus: draft\n"
        "subsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n\n## Behavior\n\nIt ingests.\n"
        "\n## Preconditions\n\nPresent.\n\n## Postconditions\n\nFresh.\n\n## Invariants\n\nAlways.\n"
        "\n## Edge cases\n\nTwo.\n\n## Test vectors\n\nOne.\n"
    )
    assert artifacts.check_text(rel, present, config=config, references=root) == []
    absent = present.replace("subsystem: SS-01", "subsystem: SS-99").replace(
        "capability: CAP-001", "capability: CAP-999"
    )
    problems = artifacts.check_text(rel, absent, config=config, references=root)
    dangling = [p for p in problems if p.code == "dangling_reference"]
    assert len(dangling) == 2, dangling  # the capability and the subsystem
    screen_rel = ".factory/specs/ux/flows/FLOW-002.md"
    dangling_screen = (
        "---\nid: \"FLOW-002\"\ntitle: Flow\nstatus: active\nscreens: [SCR-999]\n---\n\nFlow.\n"
    )
    problems = artifacts.check_text(screen_rel, dangling_screen, config=config, references=root)
    assert any(p.code == "dangling_reference" for p in problems)


def test_n15b_changed_files_against_the_whole_tree(tmp_path):
    """The reference check of a changed file reads the items the whole tree
    defines: a contract changed alone is not dangling on a missing item map
    (a widening finding)."""
    root = make_project(tmp_path)
    plant_samples(root, kinds={"subsystem", "domain-spec", "contract"})
    from vsdd.state.commits import flush

    flush(root, "test")
    contract = root / ".factory/specs/product/contracts/2.03/BC-2.03.001.md"
    contract.write_text(
        contract.read_text(encoding="utf-8").replace("Ingest one", "Ingest one, edited"),
        encoding="utf-8",
    )
    code, out, err = vsdd(root, "validate", "--changed", "--json")
    assert code == 0, out + err
    code, out, err = vsdd(
        root, "validate", ".factory/specs/product/contracts/2.03/BC-2.03.001.md", "--json"
    )
    assert code == 0, out + err
    # a capability no domain file defines is dangling, also for a lone file
    contract.write_text(
        contract.read_text(encoding="utf-8").replace("CAP-001", "CAP-009"), encoding="utf-8"
    )
    code, out, err = vsdd(root, "validate", "--changed", "--json")
    assert code == 1 and "CAP-009" in out, out + err
    code, out, err = vsdd(
        root, "validate", ".factory/specs/product/contracts/2.03/BC-2.03.001.md", "--json"
    )
    assert code == 1 and "CAP-009" in out, out + err


def test_n16_register_limits(tmp_path):
    root = make_project(tmp_path)
    config = type("C", (), {"data": {}})()
    from vsdd.state import artifacts

    def deferred(n: int, scope: str = ".factory/deferred") -> None:
        for index in range(n):
            path = root / scope / f"item-{index:03d}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "---\ntitle: Item\ntarget: unscheduled\ndecided: 2026-11-25\n---\n\nWhat is deferred.\n",
                encoding="utf-8",
            )

    deferred(40)
    assert [p.code for p in artifacts.tree_problems(root, config=config) if p.code == "register_limit"] == []
    (root / ".factory/deferred/one-more.md").write_text(
        "---\ntitle: One more\ntarget: unscheduled\ndecided: 2026-11-25\n---\n\nWhat is deferred.\n",
        encoding="utf-8",
    )
    warnings = [
        p for p in artifacts.tree_problems(root, config=config) if p.code == "register_limit"
    ]
    assert len(warnings) == 1 and warnings[0].severity == "warning"
    # the warning never turns validate red
    code, out, err = vsdd(root, "validate", "--json")
    assert code == 0 and json.loads(out)["ok"] is True
    # reviews: 50 fine, 51 warns
    reviews = root / ".factory/reviews"
    reviews.mkdir(parents=True, exist_ok=True)
    for index in range(50):
        (reviews / f"2026-11-25-lens-{index}.md").write_text(
            "---\ncommit: abc\n---\n\nFound.\n", encoding="utf-8"
        )
    assert not [p for p in artifacts.tree_problems(root, config=config) if p.code == "register_limit" if "reviews" in p.rel]
    (reviews / "2026-11-25-lens-51.md").write_text("---\ncommit: abc\n---\n\nFound.\n", encoding="utf-8")
    assert any(
        "reviews" in p.rel
        for p in artifacts.tree_problems(root, config=config)
        if p.code == "register_limit"
    )
    # 40 and 40 in two analysis scopes: none
    for scope in ("codebase", "reference"):
        for index in range(40):
            path = root / ".factory/analysis" / scope / f"f-{index:03d}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"---\ntitle: F {index}\n---\n\nFound.\n", encoding="utf-8")
    scoping = [p for p in artifacts.tree_problems(root, config=config) if p.code == "register_limit" if "analysis" in p.rel]
    assert scoping == []
    # the limit is counted over the whole tree in every mode (a widening
    # finding): --changed, whose file list holds none of the reviews, and a
    # single PATH, still see the register over its cap
    code, out, err = vsdd(root, "validate", "--changed", "--json")
    payload = json.loads(out)
    assert any(
        w["code"] == "register_limit" and "reviews" in w["path"] for w in payload["warnings"]
    ), payload
    code, out, err = vsdd(root, "validate", ".factory/deferred/item-000.md", "--json")
    payload = json.loads(out)
    assert any(
        w["code"] == "register_limit" and "reviews" in w["path"] for w in payload["warnings"]
    ), payload


def test_n17_item_defined_twice(tmp_path):
    root = make_project(tmp_path)
    for name in ("capabilities.md", "capabilities-extra.md"):
        path = root / ".factory/specs/product/domain" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\ntitle: {name}\n---\n\n## CAP-001: Twice\n", encoding="utf-8")
    from vsdd.state import artifacts

    problems = artifacts.tree_problems(root, config=type("C", (), {"data": {}})())
    twice = [p for p in problems if p.code == "id_mismatch"]
    assert len(twice) == 1
    assert "capabilities.md" in twice[0].message and "capabilities-extra.md" in twice[0].message
    assert "CAP-002" in twice[0].message  # the next free id
    assert twice[0].severity == "error"
    # and the command reports it: tree_problems is wired into vsdd validate
    code, out, err = vsdd(root, "validate", "--json")
    payload = json.loads(out)
    assert code == 1 and payload["ok"] is False
    assert any(
        p["code"] == "id_mismatch" and "CAP-002" in p["message"] for p in payload["problems"]
    ), payload
    # the twice check is against the whole tree in every mode (a widening
    # finding): with one of the two defining files the only changed file, or
    # given alone as a PATH, the collision is still reported
    from vsdd.state.commits import flush

    flush(root, "test")
    touched = root / ".factory/specs/product/domain/capabilities.md"
    touched.write_text(touched.read_text(encoding="utf-8") + "\nEdited.\n", encoding="utf-8")
    for mode in (("--changed",), (".factory/specs/product/domain/capabilities.md",)):
        code, out, err = vsdd(root, "validate", *mode, "--json")
        payload = json.loads(out)
        assert code == 1, (mode, out, err)
        assert any(
            p["code"] == "id_mismatch" and "CAP-002" in p["message"]
            for p in payload["problems"]
        ), (mode, payload)
    # an undecodable file of the item's kind, in the tree with the twice-
    # defined item: the twice check still answers — the next free id is
    # computed from the ids the scan collected, not re-read from the tree —
    # and the file is ONE unreadable problem, though both the file scan and
    # the tree scan read it (findings of the widening)
    broken = root / ".factory/specs/product/domain/broken.md"
    broken.write_bytes(b"\xff\xfe not utf-8 \x00")
    code, out, err = vsdd(root, "validate", "--json")
    payload = json.loads(out)
    assert code == 1, (out, err)  # an error report, never an internal error
    assert any(
        p["code"] == "id_mismatch" and "CAP-002" in p["message"] for p in payload["problems"]
    ), payload
    assert any(p["code"] == "unreadable" for p in payload["problems"]), payload
    unreadable = [p for p in payload["problems"] if p["code"] == "unreadable"]
    assert len(unreadable) == 1, payload


def test_n18_optional_value_list(tmp_path):
    from vsdd.state import artifacts

    config = type("C", (), {"data": {}})()
    rel = SAMPLES["spike-ledger-entry"][0]
    base = SAMPLES["spike-ledger-entry"][1]
    assert "verdict: answered" in base
    assert artifacts.check_text(rel, base, config=config) == []
    empty = base.replace("verdict: answered", "verdict: \"\"")
    assert artifacts.check_text(rel, empty, config=config) == []  # "" makes it optional
    absent = "\n".join(line for line in base.splitlines() if not line.startswith("verdict")) + "\n"
    assert artifacts.check_text(rel, absent, config=config) == []  # absent passes
    null = base.replace("verdict: answered", "verdict:")
    assert artifacts.check_text(rel, null, config=config) == []  # null passes
    # without "" in the list the key stays required
    bogus = base.replace("verdict: answered", "verdict: bogus")
    problems = artifacts.check_text(rel, bogus, config=config)
    assert any(p.code == "frontmatter_invalid" for p in problems)
    hard = artifacts.registry().kinds["spike-ledger-entry"].fm_spec
    hard_verdict = [cell for cell in hard["verdict"]]
    hard["verdict"] = [cell for cell in hard_verdict if cell != ""]
    try:
        assert artifacts._required_key_missing(
            artifacts.registry().kinds["spike-ledger-entry"], "verdict"
        )
    finally:
        hard["verdict"] = hard_verdict


def test_n18b_optional_list_and_ref_accept_empty_quotes(tmp_path):
    """``""`` is the flat empty form of an optional list or reference cell:
    absent, null and ``""`` pass, as they do for a value list (finding
    STACK-catalogue-1; the story-ready fixture writes its subsystem's
    ``depends_on`` exactly so). An optional str, int, bool or date cell
    takes null or absence only, besides its own type."""
    from vsdd.state import artifacts

    config = type("C", (), {"data": {}})()
    rel, base = SAMPLES["subsystem"]
    assert "depends_on: []" in base
    quoted = base.replace("depends_on: []", 'depends_on: ""')
    assert artifacts.check_text(rel, quoted, config=config) == []
    # the reference check skips the empty form too, the tree check on
    assert artifacts.check_text(rel, quoted, config=config, references=tmp_path) == []
    absent = "\n".join(
        line for line in base.splitlines() if not line.startswith("depends_on")
    ) + "\n"
    assert artifacts.check_text(rel, absent, config=config) == []  # absent passes
    null = base.replace("depends_on: []", "depends_on:")
    assert artifacts.check_text(rel, null, config=config) == []  # null passes
    # the emptiness belongs to list and reference cells only: an optional
    # int or bool cell takes null or absence, not "" (finding
    # widen-catalogue-r4-C1-1)
    story_rel, story_base = SAMPLES["story"]
    points_quoted = story_base.replace(
        "criticality: high\n", 'criticality: high\npoints: ""\n'
    )
    problems = artifacts.check_text(story_rel, points_quoted, config=config)
    assert any(p.code == "frontmatter_invalid" for p in problems), problems
    hs_rel, hs_base = SAMPLES["holdout-scenario"]
    must_pass_quoted = hs_base.replace("must_pass: true", 'must_pass: ""')
    problems = artifacts.check_text(hs_rel, must_pass_quoted, config=config)
    assert any(p.code == "frontmatter_invalid" for p in problems), problems
    # a value that is neither empty nor well formed stays refused
    bad = base.replace("depends_on: []", "depends_on: nope")
    problems = artifacts.check_text(rel, bad, config=config, references=tmp_path)
    assert any(p.code == "reference_malformed" for p in problems), problems


def test_n18c_story_ready_fixture_passes_check_paths(tmp_path):
    """The story-ready fixture's overlay — the thin slice's own project —
    goes through this unit's check with no error, so the unit can never
    again refuse the slice's fixture unseen (finding STACK-catalogue-1; its
    SS-01.md writes ``depends_on: ""``)."""
    import shutil

    from vsdd.state import artifacts

    fixture = (
        Path(__file__).resolve().parents[1] / "e2e" / "fixtures" / "story-ready" / "factory"
    )
    assert (fixture / "specs" / "architecture" / "SS-01.md").is_file()
    project = tmp_path / "proj"
    shutil.copytree(fixture, project / ".factory")
    config = type("C", (), {"data": {}})()
    problems = artifacts.check_paths(project, config=config)
    errors = [p for p in problems if p.severity == "error"]
    assert not errors, [f"{p.rel}: {p.code}" for p in errors[:8]]
    text = (project / ".factory" / "specs" / "architecture" / "SS-01.md").read_text(
        encoding="utf-8"
    )
    assert 'depends_on: ""' in text
    rel = ".factory/specs/architecture/SS-01.md"
    assert artifacts.check_text(rel, text, config=config, references=project) == []

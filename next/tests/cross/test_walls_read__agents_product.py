"""The product and UX agents against the whole shipped rule registry
(need N4 of ``rewrite/plans/widen/wave-2/agents-product.md``; promise P12).

X1 and X2 (``test_calls_pass``): the calls of the plan's W4 and W5, as the
product-owner and as the ux-designer, through the hook runner with every
shipped rule: the shell calls of W4 on a story-ready factory project, the
file writes and reads of W5 on a spec-stage one (the story-ready spec is
approved, and the artifacts rule freezes the spec paths of an approved
spec -- artifact_frozen), the template and asset reads of both, and the
dispatch both agents may start.

X3 (``test_controls_block``): the refusals of R4, each by its rule's tag --
an architecture write by the product-owner, a holdout read and a walled
coverage reveal by the ux-designer, a `vsdd new` call and a pipe (the
tool-only shell) -- so X1 and X2 cannot pass vacuously.

X4 (``test_method_spans_pass``): every ``vsdd``/``gate`` span of the eleven
methods, placeholders filled against the real project, through the whole
registry as each owner that has a shell, expecting exit 0 (R1's second
half: a method span that reveals a class its owner is denied -- the walled
coverage of ux-spec, say -- passes ``decide_tool_call`` and is caught only
here, at run time).

Every path is quoted with ``shlex.quote``: the temp path holds a space
(K6), so the fills exercise the single-quoted form the tool-only shell
grants (WR-agents-product-1). The provider of the read walls is
``walls-read`` (wave 1): while it is not on the tree, the file skips, the
reason naming the unit and the promise (walls-read P12)."""

from __future__ import annotations

import re
import shlex

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.lint.test_agent_files import METHOD_OWNERS
from tests.lint.test_agents_product_files import METHODS, method_spans
from tests.unit import _repo, story_ready
from vsdd.hooks import registry

PLUGIN = helpers.PLUGIN

ROWS = tuple(registry.RULES)

PO = "vsdd-factory:product-owner"
UX = "vsdd-factory:ux-designer"

#: The owners that judge a shell span, in L5 and here.
SHELL_OWNERS = ("product-owner", "architect", "ux-designer")

#: The type prefix of the walls rows.
TYPE = "vsdd-factory:"

#: The W5 contents, each what its registry row accepts -- the frontmatter
#: keys of the kind, the contract's six headings, the identifiers
#: well-formed (the write hooks judge the content of every state file):
#: the prd and the brief are their templates, read in the test.
CONTRACT = (
    "---\n"
    "id: BC-1.01.001\n"
    "title: The balance is exact\n"
    "status: draft\n"
    "subsystem: SS-01\n"
    "capability: CAP-001\n"
    "origin: new\n"
    "---\n"
    "## Behavior\nThe balance behaves as the ledger says.\n"
    "## Preconditions\nThe ledger exists.\n"
    "## Postconditions\nThe balance is shown.\n"
    "## Invariants\nThe balance never dips.\n"
    "## Edge cases\nAn overdraw is refused.\n"
    "## Test vectors\nbalance 1, debit 2: refused.\n"
)
HOLDOUT_SCENARIO = (
    "---\n"
    "id: HS-001\n"
    "title: The ledger lies\n"
    "status: active\n"
    "contracts: [BC-1.01.001]\n"
    "category: flow\n"
    "must_pass: true\n"
    "---\n"
    "The scenario the ledger must survive.\n"
)
SCREEN = (
    "---\n"
    "id: SCR-001\n"
    "title: The balance screen\n"
    "status: active\n"
    "---\n"
    "The screen shows the balance.\n"
)


def _provider_absent() -> str:
    """The walls-read promise's provider: its rule row and its module. The
    empty string when the provider is on the tree."""
    if not any(getattr(entry, "id", "") == "read-walls" for entry in ROWS):
        return "walls-read P12"
    try:
        import vsdd.rules.read_walls  # noqa: F401
    except ImportError:
        return "walls-read P12"
    return ""


_ABSENT = _provider_absent()
pytestmark = pytest.mark.skipif(
    bool(_ABSENT),
    reason=f"{_ABSENT or 'walls-read P12'}: the provider of the cross promise is not on this tree",
)


def _run(root, agent_type, tool, tool_input):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-agents-product",
        "agent_id": "agent-a2a",
        "agent_type": agent_type,
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }
    environment = base_env(root, {"CLAUDE_PLUGIN_ROOT": str(PLUGIN)})
    return helpers.run_hook(payload, "gate", entries=ROWS, env=environment)


def _pass(root, agent_type, tool, tool_input):
    code, _out, err = _run(root, agent_type, tool, tool_input)
    assert code == 0, (agent_type, tool, err)


def _blocked(root, agent_type, tool, tool_input, tag):
    code, _out, err = _run(root, agent_type, tool, tool_input)
    assert code == 10, (agent_type, tool, err)
    assert tag in err, err


def _filled(span: str, project) -> str:
    """The span's placeholders against the real project: the project
    directory quoted with ``shlex.quote`` (single quotes, a space inside),
    the rest a safe literal."""
    fills = {
        "<project dir>": shlex.quote(str(project)),
        "<id>": "BC-1.01.001",
        "<kind>": "contract",
        "<path>": ".factory/specs/product/prd.md",
        "<part>": "product",
    }
    filled = re.sub(r"<[^<>]+>", lambda m: fills.get(m.group(0), "x"), span)
    if not filled.startswith("vsdd"):
        filled = "vsdd " + filled
    return filled


def test_missing_rows_fail_loudly():
    """The three rules of the plan's 3.2 are shipped rows, once each."""
    shipped = [entry.id for entry in ROWS if entry.id in ("write-scopes", "gate-guard", "read-walls")]
    assert sorted(shipped) == ["gate-guard", "read-walls", "write-scopes"]


def test_calls_pass(tmp_path):
    """X1 and X2: the shell calls of W4 and the file work of W5."""
    project = story_ready.make_project(tmp_path / "my proj")
    # The W5 writes and read-backs run on a spec-stage project (built with
    # the real init): the story-ready project's spec is approved, and the
    # artifacts rule freezes the spec paths of an approved spec. The path
    # keeps its space (K6).
    spec_stage = _repo.make_project(tmp_path / "spec stage")
    templates = PLUGIN / "templates"
    def q(value):
        return shlex.quote(str(value))
    # W4, as the product-owner: `gate spec`'s parts are product,
    # architecture, ux and scenarios (WR-agents-product-9).
    _pass(project, PO, "Bash", {"command": f"vsdd -C {q(project)} list contract --json"})
    _pass(project, PO, "Bash", {"command": f"vsdd -C {q(project)} refs BC-1.01.001"})
    _pass(project, PO, "Bash", {"command": f"vsdd -C {q(project)} coverage --include-walled"})
    _pass(
        project, PO, "Bash",
        {"command": f"vsdd -C {q(project)} gate spec --only product --wait 540 --json"},
    )
    # W4, as the ux-designer.
    _pass(project, UX, "Bash", {"command": f"vsdd -C {q(project)} list screen --json"})
    _pass(project, UX, "Bash", {"command": f"vsdd -C {q(project)} path SCR-001 --json"})
    _pass(project, UX, "Bash", {"command": f"vsdd -C {q(project)} gate spec --only ux --json"})
    # W5, on the spec-stage project: the product-owner writes a contract,
    # the prd, the brief and a scenario, and reads one back; the prd and
    # the brief start from their templates.
    _pass(
        spec_stage, PO, "Write",
        {
            "file_path": str(spec_stage / ".factory/specs/product/contracts/1.01/BC-1.01.001.md"),
            "content": CONTRACT,
        },
    )
    _pass(
        spec_stage, PO, "Write",
        {"file_path": str(spec_stage / ".factory/specs/product/prd.md"),
         "content": (templates / "prd.md").read_text(encoding="utf-8")},
    )
    _pass(
        spec_stage, PO, "Write",
        {"file_path": str(spec_stage / ".factory/specs/product/brief.md"),
         "content": (templates / "brief.md").read_text(encoding="utf-8")},
    )
    _pass(
        spec_stage, PO, "Write",
        {"file_path": str(spec_stage / ".factory/holdout/HS-001.md"), "content": HOLDOUT_SCENARIO},
    )
    _pass(spec_stage, PO, "Read", {"file_path": str(spec_stage / ".factory/specs/product/contracts/1.01/BC-1.01.001.md")})
    _pass(spec_stage, PO, "Read", {"file_path": str(spec_stage / ".factory/holdout/HS-001.md")})
    # W5: the ux-designer writes a screen and a design-system file.
    _pass(
        spec_stage, UX, "Write",
        {"file_path": str(spec_stage / ".factory/specs/ux/screens/SCR-001.md"), "content": SCREEN},
    )
    _pass(
        spec_stage, UX, "Write",
        {"file_path": str(spec_stage / ".factory/specs/ux/design-system/tokens.json"), "content": "{}"},
    )
    # W5: the reads of the plugin's own files -- the product-owner's template
    # and method reads, the ux-designer's template read and its Glob of the
    # design-system starter, the product-owner's asset read (WR-agents-
    # product-9: the rows W5 promises, so X2 cannot pass without them).
    _pass(project, PO, "Read", {"file_path": str(PLUGIN / "templates" / "contract.md")})
    _pass(project, PO, "Read", {"file_path": str(PLUGIN / "methods" / "domain-spec.md")})
    _pass(project, PO, "Read", {"file_path": str(PLUGIN / "assets" / "design-system" / "constraints.yaml")})
    _pass(project, UX, "Read", {"file_path": str(PLUGIN / "templates" / "screen.md")})
    _pass(project, UX, "Read", {"file_path": str(PLUGIN / "assets" / "design-system" / "tokens/colors.json")})
    _pass(
        project, UX, "Glob",
        {"pattern": "assets/design-system/**", "path": str(PLUGIN)},
    )
    # W5: both start the spike runner (the Agent dispatch; no shipped rule
    # judges the Task tool, and the whole registry must leave it alone).
    _pass(
        project, PO, "Agent",
        {
            "subagent_type": "vsdd-factory:spike-runner",
            "description": "A spike",
            "prompt": "Why the ledger fails",
        },
    )
    _pass(
        project, UX, "Agent",
        {
            "subagent_type": "vsdd-factory:spike-runner",
            "description": "A spike",
            "prompt": "Why the flow stalls",
        },
    )


def test_controls_block(tmp_path):
    """X3: the refusals of R4, each by its rule's tag."""
    project = story_ready.make_project(tmp_path / "my proj")
    def q(value):
        return shlex.quote(str(value))
    # PO writes an architecture file: write-scopes refuses the class.
    _blocked(
        project, PO, "Write",
        {"file_path": str(project / ".factory/specs/architecture/overview.md"), "content": "x"},
        "write-scopes/class_not_granted",
    )
    # UX cannot read holdout scenarios: read-walls refuses the class.
    _blocked(
        project, UX, "Read",
        {"file_path": str(project / ".factory/holdout/HS-001.md")},
        "read-walls/class_denied",
    )
    # UX's coverage with the flag reveals holdout: read-walls refuses.
    _blocked(
        project, UX, "Bash",
        {"command": f"vsdd -C {q(project)} coverage --include-walled"},
        "read-walls/reveal_denied",
    )
    # PO runs `vsdd new`: no group of its row grants it.
    _blocked(project, PO, "Bash", {"command": f"vsdd -C {q(project)} new contract"}, "gate-guard/not_granted")
    # PO pipes: the row is tool_only, one vsdd call a command.
    _blocked(
        project, PO, "Bash",
        {"command": f"vsdd -C {q(project)} list contract --json | head"},
        "gate-guard/tool_only",
    )


def test_method_spans_pass(tmp_path):
    """X4: every vsdd/gate span of the eleven methods, placeholders filled
    against the real project, passes the whole registry as each owner that
    has a shell (R1's second half)."""
    project = story_ready.make_project(tmp_path / "my proj")
    judged = 0
    for name in METHODS:
        text = (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")
        spans = method_spans(text)
        assert spans, f"methods/{name}.md names no vsdd call"
        for owner in METHOD_OWNERS.get(name, []):
            if owner not in SHELL_OWNERS:
                continue  # an owner without Bash judges no shell span
            for span in spans:
                _pass(project, TYPE + owner, "Bash", {"command": _filled(span, project)})
                judged += 1
    assert judged >= 20, judged

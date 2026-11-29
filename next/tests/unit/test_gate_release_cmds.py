"""The command rows of the release gate (plan gate-release.md 3.6, 3.7):
``ui``'s due table, ``docs``' owner, and 3.7 leaving ``wave-checks``'
findings unchanged."""

from tests.unit import release_project as rp
from tests.unit import wave_checks_project, wave_project
from vsdd.gates import treejob
from vsdd.gates.checks import command_row

KEYS = {}


def _scope(ns, key="cmds0000tests000"):
    from vsdd.config import load
    from vsdd.state import worktrees

    return treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                         cycle=ns.cycle, base=ns.base, head=ns.head,
                         tree=worktrees.integration_path(ns.root),
                         config=load(ns.root / ".factory" / "factory.toml"),
                         stories=ns.units, key=key)


def _run(ns, rows, key):
    from tests.unit.wave_project import job_context

    scope = _scope(ns, key)
    built = treejob.load(rows)
    ctx = job_context(ns.root, key=key)
    return treejob.run_checks(ctx, scope, built)


def test_ui_due_table(tmp_path, tmp_path_factory):
    """``ui``: neither, ``project.ui``, a ``ui`` story; the finding stays
    the wave-checks one."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS, ui_check="true"),
                 name="plain")
    ns.units = []
    answer = _run(ns, [("ui", "vsdd.gates.checks.release_rows:UI")],
                  "cmds0001tests000")
    assert answer.metrics["skipped"].get("ui") == "the project and no story of the cycle has ui"

    wave_project.set_keys(ns.root, "project", **{"ui": True})
    ns.units = []
    answer = _run(ns, [("ui", "vsdd.gates.checks.release_rows:UI")],
                  "cmds0002tests000")
    assert not answer.failures, answer.failures
    # the row measured, not skipped: project.ui alone makes it due (3.6)
    assert "ui" not in answer.metrics["skipped"], answer.metrics["skipped"]
    assert not answer.metrics["skipped"], answer.metrics["skipped"]
    assert answer.metrics["checks"]["ui"]["passed"] is True

    other = tmp_path_factory.mktemp("story-ui")
    ns2 = rp.make(other, stories=None, commands=dict(KEYS, ui_check="true"))
    wave_checks_project.edit_story(ns2, "S-9.01", ui="true")
    ns2.units = [{"id": "S-9.01", "ui": True}]
    answer = _run(ns2, [("ui", "vsdd.gates.checks.release_rows:UI")],
                  "cmds0003tests000")
    assert not answer.failures, answer.failures


def test_docs_owner(tmp_path):
    """``docs``: due when ``commands.docs_check`` is set; its failing-command
    finding carries the owner ``technical-writer`` and the category
    ``docs`` (3.6, 3.7)."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS, docs_check="exit 3"))
    ns.units = []
    answer = _run(ns, [("docs", "vsdd.gates.checks.release_rows:DOCS")],
                  "cmds0004tests000")
    assert answer.failures, "a failing docs command fails the row"
    made = answer.findings[0]
    assert made["owner"] == "technical-writer"
    assert made["category"] == "docs"


def test_command_row_defaults(tmp_path, tmp_path_factory):
    """3.7: the keywords default to today's behaviour — ``wave-checks``'
    own rows answer what they answered."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS, ui_check="exit 3"))
    ns.units = [{"id": "S-9.01", "ui": True}]
    answer = _run(ns, [("ui", "vsdd.gates.checks.ui:CHECK")], "cmds0005tests000")
    del ns
    assert answer.failures, "the wave gate's ui row still fails on the exit"
    made = answer.findings[0]
    assert made["owner"] == "implementer" and made["category"] == "integration"

    # the shell keyword: a refused command text fails the row, nothing runs
    other = tmp_path_factory.mktemp("shell")
    ns2 = rp.make(other, stories=None, commands=dict(KEYS))
    ns2.units = []

    def bad_shell(scope):
        raise ValueError("the command is not usable")

    row = command_row("fuzz", "fuzz", lambda scope: "", shell=bad_shell)
    from tests.unit.wave_project import job_context

    scope = _scope(ns2, "cmds0006tests000")
    answer = treejob.run_checks(job_context(ns2.root, key="cmds0006tests000"),
                                scope, [row])
    assert answer.failures == ["fuzz: the command is not usable"]
    assert answer.findings[0]["spec_ref"] == "shell"

"""The ``purity-advice`` rule: the pure-path classifier at the defaults (D5),
the advice and the event, the written text (D4), the configuration and the
exemptions (1.4 row 6), and the unexpected input (5.1). ``tp``'s project path
carries a space and a non-ASCII letter (the plan's environment)."""

from __future__ import annotations

from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.rules.purity_advice import DEFAULT_PATTERNS

ROW = next(row for row in registry.RULES if row.id == "purity-advice")

ADVICE_LEAF = "vsdd-factory advice [purity-advice/side_effect_in_pure_core]"


def _project(tmp_path, name="püre & prûj") -> Path:
    """A bare project whose path carries a space and a non-ASCII letter."""
    root = tmp_path / name
    root.mkdir(exist_ok=True)
    (root / ".factory").mkdir(exist_ok=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    return root


def _fire(project, payload, entries=(ROW,)):
    payload = dict(payload)
    payload["cwd"] = str(project)
    return helpers.run_hook(
        payload, "gate", entries=entries,
        env=base_env(project, {"VSDD_EVENTS_DIR": str(project / ".factory/local/events")}),
    )


def _edit_payload(project, file_path, **tool_input) -> dict:
    value = helpers.payload("PreToolUse/session-rules-edit.json")
    value["cwd"] = str(project)
    value["tool_input"] = {"file_path": str(file_path), "old_string": "a", "new_string": "b"}
    value["tool_input"].update(tool_input)
    return value


def test_examples(tmp_path):
    """D5 at the defaults: yes to ``src/pure/m.rs``, ``crates/a/src/pure/t.rs``,
    ``src/core/x.rs``, ``src/t_pure.rs`` and ``web/a.pure.ts`` — each matched on
    a trailing part of the path after a ``/`` too; no to ``pure/m.rs`` from the
    root (no ``*/pure/**``), ``src/purely/x.rs``, ``core.rs``, ``src/t_pure.rs.bak``
    and ``.factory/specs/core/x.md``; none on an empty pattern list."""
    project = _project(tmp_path)
    yes = [
        "src/pure/m.rs", "crates/a/src/pure/t.rs", "src/core/x.rs",
        "src/t_pure.rs", "web/a.pure.ts",
    ]
    no = ["pure/m.rs", "src/purely/x.rs", "core.rs", "src/t_pure.rs.bak"]

    def edit(rel):
        return _edit_payload(project, project / rel, new_string="println!(\"x\")")

    for rel in yes:
        code, out, err = _fire(project, edit(rel))
        assert code == 0, (rel, err)
        assert ADVICE_LEAF in out, rel
    for rel in no:
        code, out, err = _fire(project, edit(rel))
        assert code == 0, (rel, err)
        assert out == "", (rel, out)

    # .factory/ is never pure, whatever the path says:
    code, out, err = _fire(project, edit(".factory/specs/core/x.md"))
    assert code == 0 and out == ""

    # A path outside the project: no advice.
    outer = tmp_path / "elsewhere"
    outer.mkdir()
    code, out, err = _fire(project, edit(outer / "src/pure/m.rs"))
    assert code == 0 and out == ""


def test_advice(tmp_path):
    """The advice message and its ``rule.advise`` event are both on the
    record."""
    import json as _json

    project = _project(tmp_path)
    target = project / "src" / "pure" / "m.rs"
    code, out, err = _fire(project, _edit_payload(project, target,
                                                  new_string="File::create(&p)\n"))
    assert code == 0 and err == ""
    assert ADVICE_LEAF in out
    assert "src/pure/m.rs is on a pure-core path and this Edit writes File::create" in out
    lines = [
        line
        for day in sorted((project / ".factory/local/events").glob("*.jsonl"))
        for line in day.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    advise = [_json.loads(line) for line in lines
              if _json.loads(line).get("type") == "rule.advise"]
    assert len(advise) == 1
    assert advise[0].get("rule") == "purity-advice"
    assert advise[0].get("code") == "side_effect_in_pure_core"


def test_written_text(tmp_path):
    """D4: the rule judges the text the call writes. Clean text first; an
    Edit whose old text alone holds the pattern gives no advice; the second
    edit of a MultiEdit does."""
    project = _project(tmp_path)
    # A Write with clean content, no advice:
    payload = helpers.payload("PreToolUse/session-rules-write.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"file_path": str(project / "src/pure/c.rs"),
                             "content": "fn main() {}\n"}
    code, out, err = _fire(project, payload)
    assert code == 0 and out == ""

    # An Edit whose old_string alone carries the pattern: none.
    code, out, err = _fire(project, _edit_payload(
        project, project / "src/pure/m.rs", old_string="println!(\"old\")",
        new_string="fn f() {}\n"))
    assert code == 0 and out == ""

    # A MultiEdit whose second edit writes a pattern: advice, once.
    payload = helpers.payload("PreToolUse/session-rules-edit.json")
    payload["cwd"] = str(project)
    payload["tool_name"] = "MultiEdit"
    payload["tool_input"] = {
        "file_path": str(project / "src/pure/m.rs"),
        "edits": [
            {"old_string": "a", "new_string": "fn g() {}\n"},
            {"old_string": "b", "new_string": "std::fs::read(p)\n"},
        ],
    }
    code, out, err = _fire(project, payload)
    assert code == 0
    assert out.count(ADVICE_LEAF) == 1
    assert "writes std::fs" in out

    # Across a MultiEdit's edits the patterns are reported in the configured
    # order, not by first appearance (WR-review 7): std::fs precedes fetch(.
    payload["tool_input"] = {
        "file_path": str(project / "src/pure/m.rs"),
        "edits": [
            {"old_string": "a", "new_string": "fetch(x)\n"},
            {"old_string": "b", "new_string": "std::fs::read(p)\n"},
        ],
    }
    code, out, err = _fire(project, payload)
    assert code == 0
    assert "writes std::fs, fetch(" in out


def test_configured(tmp_path):
    """1.4 row 6: the configured pure paths and patterns are the rule's own
    keys; an off-strength rule is skipped; the pattern list order holds."""
    project = _project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n"
        "[hooks.rules.purity-advice]\n"
        'pure_paths = ["**/kern/**"]\n'
        'side_effect_patterns = ["std::io::stdin", "println!"]\n',
        encoding="utf-8",
    )
    # Outside the configured paths: nothing, even with a default pattern.
    code, out, err = _fire(project, _edit_payload(
        project, project / "src/pure/m.rs", new_string="println!(\"x\")"))
    assert code == 0 and out == ""
    # Inside, with the configured patterns, in the configured order:
    code, out, err = _fire(project, _edit_payload(
        project, project / "lib/kern/n.rs",
        new_string="std::io::stdin();\nprintln!(\"x\");\n"))
    assert code == 0
    assert "writes std::io::stdin, println!" in out


def test_symlinked_project(tmp_path):
    """A project reached through a symlinked directory still advises: the
    resolved target is compared with the resolved root (WR-review 8). The
    story worktree's ``.git`` pointer is spelled through the link, so the
    project walk keeps the link's spelling while the edited file's resolve
    does not — the disagreement only the rule's resolved root settles."""
    real = _project(tmp_path, name="real projekt")
    link = tmp_path / "lïnk & prüj"
    link.symlink_to(tmp_path, target_is_directory=True)

    def fired(p):
        return _fire(p, _edit_payload(p, p / "src/pure/m.rs", new_string="println!(\"x\")"))

    # Through the project's own path, advice as always:
    code, out, err = fired(real)
    assert code == 0 and ADVICE_LEAF in out

    # A story worktree whose .git pointer is spelled through the link, the
    # call sitting in the worktree and naming the edited file through it too:
    # the walk adopts the pointer's spelling for the project root, the file
    # resolves to the real spelling, and the rule must compare the two
    # resolved. An edit of worktree/src/pure/m.rs advises.
    worktree = real / ".worktrees" / "S-8.01"
    (worktree / "src" / "pure").mkdir(parents=True, exist_ok=True)
    git_dir = real / ".git" / "worktrees" / "S-8.01"
    git_dir.mkdir(parents=True, exist_ok=True)
    (worktree / ".git").write_text(
        f"gitdir: {link / 'real projekt' / '.git' / 'worktrees' / 'S-8.01'}\n",
        encoding="utf-8",
    )
    (git_dir / "HEAD").write_text("ref: story/S-8.01\n", encoding="utf-8")

    through = link / "real projekt" / ".worktrees" / "S-8.01"
    payload = _edit_payload(real, through / "src/pure/m.rs", new_string="println!(\"x\")")
    payload["cwd"] = str(through)
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(ROW,),
        env=base_env(real, {"VSDD_EVENTS_DIR": str(real / ".factory" / "local" / "events")}),
    )
    assert code == 0, err
    assert ADVICE_LEAF in out


def test_bad_glob_reported(tmp_path, monkeypatch):
    """5.1 (WR-review 9): a configured glob that does not compile is no
    silent non-match — it is logged as ``rule.error`` — and the other globs
    still answer. (The compiler turns glob text into escaped literals, which
    practically never raises, so the compile fault itself is stood up as a
    double.)"""
    import json as _json
    import re as _re

    import vsdd.globs as globs_module

    project = _project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n"
        "[hooks.rules.purity-advice]\n"
        "pure_paths = [\"([bad\", \"**/pure/**\"]\n",
        encoding="utf-8",
    )
    real = globs_module.glob_regex

    def flaky(glob):
        if glob == "([bad":
            raise _re.error("probe: bad glob")
        return real(glob)

    monkeypatch.setattr(globs_module, "glob_regex", flaky)
    code, out, err = _fire(project, _edit_payload(
        project, project / "src/pure/m.rs", new_string="println!(\"x\")"))
    assert code == 0 and err == ""
    assert ADVICE_LEAF in out  # the good glob still advises
    lines = [
        _json.loads(line)
        for day in sorted((project / ".factory/local/events").glob("*.jsonl"))
        for line in day.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    faults = [e for e in lines if e.get("type") == "rule.error"]
    assert any("bad pure_paths glob" in str(e.get("error")) for e in faults)


def test_spike_and_off(tmp_path):
    """A spike-exempt rule is skipped in a spike; a rule at ``off`` never
    answers; the defaults' patterns are the old script's, in its order."""
    project = _project(tmp_path, name="spike-proj")
    payload = _edit_payload(project, project / "src/pure/m.rs",
                            new_string="println!(\"x\")")

    # Off:
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks.rules.purity-advice]\nstrength = \"off\"\n",
        encoding="utf-8",
    )
    code, out, err = _fire(project, payload)
    assert code == 0 and out == ""

    # In a spike (a worktree named spike-* whose branch is spike/<name>):
    spike = project / ".worktrees" / "spike-x"
    (spike / "src/pure").mkdir(parents=True, exist_ok=True)
    git_dir = project / ".git" / "worktrees" / "spike-x"
    git_dir.mkdir(parents=True, exist_ok=True)
    (spike / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: spike/x\n", encoding="utf-8")
    (project / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    payload = _edit_payload(project, spike / "src/pure/m.rs", new_string="println!(\"x\")")
    code, out, err = _fire(project, payload)
    assert code == 0 and out == ""

    assert DEFAULT_PATTERNS == (
        "std::fs", "std::env::var", "std::process", "std::io::stdin", "reqwest",
        "hyper::", "tokio::spawn", "tokio::time::sleep", "tokio::fs", "println!",
        "eprintln!", "File::open", "File::create", "fetch(", "process.env",
        "fs.readFile", "fs.writeFile",
    )


def test_unexpected_input(tmp_path):
    """5.1: no ``file_path``, a non-string text, a name with a space or a
    non-ASCII letter or ``*``, empty lists — no advice, no ``rule.error``; the
    odd name on a pure path still advises."""
    project = _project(tmp_path)

    # No file_path:
    payload = helpers.payload("PreToolUse/session-rules-edit.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"old_string": "a", "new_string": "println!(\"x\")"}
    code, out, err = _fire(project, payload)
    assert code == 0 and out == ""
    # A non-string text:
    payload = _edit_payload(project, project / "src/pure/m.rs", new_string=17)
    code, out, err = _fire(project, payload)
    assert code == 0 and out == ""
    # Empty pattern list:
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks.rules.purity-advice]\nside_effect_patterns = []\n",
        encoding="utf-8",
    )
    code, out, err = _fire(project, _edit_payload(
        project, project / "src/pure/m.rs", new_string="println!(\"x\")"))
    assert code == 0 and out == ""

    # The odd name on a pure path still advises; nothing crashed:
    (project / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    odd = project / "src/pure/wé & rd *.rs"
    code, out, err = _fire(project, _edit_payload(project, odd, new_string="println!(\"x\")"))
    assert code == 0
    assert ADVICE_LEAF in out
    lines = [
        line
        for day in sorted((project / ".factory/local/events").glob("*.jsonl"))
        for line in day.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    types = {lo(line).get("type") for line in lines}
    assert "rule.error" not in types


def lo(line):
    import json as _json

    return _json.loads(line)

"""The unclassified refusal names the class the file is known by
(finding ORCH-587).

The ``unclassified`` block's fix once took the class from the caller's
first product grant, whatever the file is: for a manifest written by
``devops`` — whose row grants ``ci`` first — it printed ``ci =
["pyproject.toml"]``, and a person who typed the printed line got a
manifest of the class ``ci``, which the implementer's row does not grant,
while the file's dependencies were still read by its name. The hint now
names the class by the file where the product knows it: a manifest
basename of state/detection.py's list, or one delivery/dependencies.py has
a reader for, is ``manifests``; a readme's name is ``docs``; and the
caller's first grant answers only where no home names the file, as on the
base. The sentence names the person's command beside the file. No verdict
changes: every case here is refused ``unclassified`` at exit 10, exactly
as it was, and every case runs through the real hook runner.

Red first on the base (measured 2026-12-06 at the worktree cut 8ad68652):
the devops and implementer manifest cases and the docs case printed the
caller's first grant instead of the file's class.

The follow-up findings sharpen what the first round made. Where the
class's [paths] key already holds globs, the person's command sets the
same merged list the printed line reads — ``vsdd config set`` replaces the
key's whole value, so a command that carried the new pattern alone would
drop the globs the printed line keeps (finding
co-final-product-18-C1-1). The class is named only where the printed
pattern answers it — a path of one component, or one whose first component
is ``docs`` — and a deeper readme, docs folder or manifest keeps the
caller's first grant as on the base (finding co-final-product-18-C1-2).
The rule's manifest set is spelled after state/detection.py's own, and a
test holds the two in step (finding co-final-product-18-C1-3). Each item of the printed list is a TOML basic
string and the command's value is one shell word, so a name that holds a
quote prints as TOML and splits to one word (finding
co-final-product-18-C2-1).
"""

from __future__ import annotations

import os
import pty
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.hooks.model import Ctx, RuleConfig

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

NEXT = Path(__file__).resolve().parents[2]
BIN_VSDD = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"

MANIFEST_COMMAND = "vsdd config set paths.manifests '[\"pyproject.toml\"]'"

MERGED_MANIFEST_COMMAND = (
    "vsdd config set paths.manifests '[\"setup.cfg\", \"pyproject.toml\"]'"
)

ADD_CI_COMMAND = "vsdd config set paths.ci '[\"setup.cfg\"]'"


def _write_payload(p, relative: str, agent_type: str) -> dict:
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = agent_type
    payload["tool_input"] = {"file_path": str(p.worktree / relative)}
    return payload


def _refused_block(p, relative: str, agent_type: str):
    """The ``unclassified`` block for one Write in the story's worktree: the
    verdict comes from the real hook runner, the words from the rule's
    block."""
    payload = _write_payload(p, relative, agent_type)
    code, _out, err = helpers.run_hook(
        payload, "gate", entries=(ROW,), env=base_env(p.root)
    )
    assert code == 10, err
    assert "write-scopes/unclassified" in err, err
    ctx = Ctx(payload, base_env(p.root), "gate", str(p.root))
    block = ROW.load()(ctx, RuleConfig())
    assert block is not None and block.code == "unclassified", block
    return block


def _path_env() -> dict:
    """The environment a ``bin/vsdd`` call of the suite runs under: a PATH
    that carries uv and the interpreter, bytecode written nowhere."""
    parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in parts:
                parts.insert(0, parent)
    return {"PATH": ":".join(parts), "PYTHONDONTWRITEBYTECODE": "1"}


def _printed_command(fix: str) -> str:
    """The person's command the hint prints: after the last
    ``or the person runs ``, before the sentence's full stop."""
    tail = fix.rsplit("or the person runs ", 1)[1]
    assert tail.endswith("."), tail
    command = tail[:-1]
    assert command.startswith("vsdd config set "), command
    return command


def _run_bin(root, args: list[str]):
    """One run of ``bin/vsdd`` with a pty as standard input, as a person: no
    ``VSDD_CALLER``, a HOME above the root, bytecode written nowhere — as
    tests/unit/test_config_set_cmd.py::_run_bin takes it."""
    env = _path_env()
    env["HOME"] = str(Path(root).parent)
    master, slave = pty.openpty()
    try:
        return subprocess.run(
            [str(BIN_VSDD), "-C", str(root), *args],
            capture_output=True,
            text=True,
            env=env,
            stdin=slave,
            timeout=120,
        )
    finally:
        os.close(master)
        os.close(slave)


def test_devops_refused_a_manifest_read_manifests(tmp_path):
    """``devops`` refused a manifest the row's first grant does not name:
    the fix names ``manifests``, not ``ci``, and the person's command beside
    the file (red first: the printed line read ``ci =
    ["pyproject.toml"]``)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    block = _refused_block(p, "pyproject.toml", "vsdd-factory:devops")
    assert 'manifests = ["pyproject.toml"]' in block.fix, block.fix
    assert MANIFEST_COMMAND in block.fix, block.fix
    assert "ci = [" not in block.fix, block.fix


def test_implementer_refused_a_manifest_read_manifests(tmp_path):
    """The implementer's first grant is ``source``: the manifest is named
    ``manifests`` all the same, for the class is the file's, not the
    caller's."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    block = _refused_block(p, "pyproject.toml", "vsdd-factory:implementer")
    assert 'manifests = ["pyproject.toml"]' in block.fix, block.fix
    assert MANIFEST_COMMAND in block.fix, block.fix
    assert "source = [" not in block.fix, block.fix


def test_a_doc_is_named_docs(tmp_path):
    """A file under a docs directory the [paths] globs do not name is
    offered to the ``docs`` class, not to the caller's first grant (red
    first: the printed line read ``ci = ["docs/guide.md"]``). The class's
    seeded globs — the doc names detection always puts there — are merged
    around the new one."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    (p.worktree / "docs").mkdir(exist_ok=True)
    block = _refused_block(p, "docs/guide.md", "vsdd-factory:devops")
    assert "docs = " in block.fix, block.fix
    assert '"docs/**"' in block.fix, block.fix
    assert "vsdd config set paths.docs" in block.fix, block.fix
    assert "ci = [" not in block.fix, block.fix


def test_an_unknown_name_reads_the_first_grant(tmp_path):
    """A file no home names the class of reads the caller's first product
    grant, as on the base: ``ci`` for devops — the key seeded with no globs,
    the printed line the merged form that replaces it — and ``source`` for
    the implementer, whose seeded glob the printed line merges around it."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    block = _refused_block(p, "setup.cfg", "vsdd-factory:devops")
    assert 'ci = ["setup.cfg"]' in block.fix, block.fix
    block = _refused_block(p, "setup.cfg", "vsdd-factory:implementer")
    assert 'source = ["src/**", "setup.cfg"]' in block.fix, block.fix


def test_a_merged_line_keeps_the_command(tmp_path):
    """Where the class's [paths] key already holds globs, the printed line
    merges them so it can replace the key whole — and the person's command
    sets the same merged list, for ``vsdd config set`` replaces the key's
    whole value (finding co-final-product-18-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    from tests.unit._repo import set_keys

    set_keys(p.root, "paths", manifests=["setup.cfg"])
    block = _refused_block(p, "pyproject.toml", "vsdd-factory:devops")
    assert (
        'read manifests = ["setup.cfg", "pyproject.toml"]' in block.fix
    ), block.fix
    assert MERGED_MANIFEST_COMMAND in block.fix, block.fix


def test_the_printed_command_sets_the_merged_class(tmp_path):
    """The command the hint prints, typed through ``bin/vsdd`` as a person,
    leaves both the new file and the class's earlier globs writable:
    ``source`` keeps ``src/**`` beside the new name, and a Write of each
    passes afterwards (red first: the printed command once carried the
    pattern alone, and a Write of ``src/new.rs`` came out unclassified —
    finding co-final-product-18-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    block = _refused_block(p, "setup.cfg", "vsdd-factory:implementer")
    command = _printed_command(block.fix)
    assert command == "vsdd config set paths.source '[\"src/**\", \"setup.cfg\"]'", (
        command
    )
    proc = _run_bin(p.root, shlex.split(command)[1:])
    assert proc.returncode == 0, proc.stderr
    factory = (p.root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert 'source = ["src/**", "setup.cfg"]' in factory, factory
    for name in ("setup.cfg", "src/new.rs"):
        payload = _write_payload(p, name, "vsdd-factory:implementer")
        code, _out, err = helpers.run_hook(
            payload, "gate", entries=(ROW,), env=base_env(p.root)
        )
        assert code == 0, (name, code, err)


def test_requirements_txt_reads_manifests_by_the_reader(tmp_path):
    """A requirements file is no detection manifest name, but
    delivery/dependencies.py keeps a reader for one: the hint names
    ``manifests`` all the same, for the product reads such a file's
    dependencies by its name (red first at the confirm: dropping the reader
    half of the manifest question left this case green)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    block = _refused_block(p, "requirements-dev.txt", "vsdd-factory:devops")
    assert 'manifests = ["requirements-dev.txt"]' in block.fix, block.fix
    assert "ci = [" not in block.fix, block.fix


def test_a_root_readme_is_named_docs_when_outside_the_class(tmp_path):
    """A root readme whose name the seeded docs globs no longer carry is
    still named ``docs`` — the class is the product's knowledge of the name,
    not the seeded glob's (red first at the confirm: dropping the readme
    half of the docs question left this case green)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    from tests.unit._repo import set_keys

    set_keys(p.root, "paths", docs=["docs/**"])
    block = _refused_block(p, "README.md", "vsdd-factory:implementer")
    assert 'docs = ["docs/**", "README.md"]' in block.fix, block.fix
    assert "source = [" not in block.fix, block.fix


def test_a_key_with_no_list_takes_the_add_line(tmp_path):
    """Where the class's key holds no list of strings — the rule's own
    condition for the add branch — the refusal prints the add line and its
    command beside it (red first at the confirm: the branch's command could
    be dropped and every test stayed green). The verdict is the real
    runner's; the words come from the rule itself, given a project whose
    ``ci`` key holds a bare string. A key the file lacks outright would not
    reach the branch: the config's defaults refill every removed key, so
    the merged line is printed again (measured 2026-12-06)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    payload = _write_payload(p, "setup.cfg", "vsdd-factory:devops")
    code, _out, err = helpers.run_hook(
        payload, "gate", entries=(ROW,), env=base_env(p.root)
    )
    assert code == 10, err
    assert "write-scopes/unclassified" in err, err
    from vsdd.config import Config
    from vsdd.rules.write_scopes import _unclassified_fix

    class _Holder:
        root = p.root
        config = Config({"schema": 1, "paths": {"ci": "setup.cfg"}})

    class _Grant:
        cls = "ci"
        method = ""
        create = False

    fix = _unclassified_fix(Path(p.worktree / "setup.cfg"), _Holder(), [_Grant()])
    assert 'Ask the person to add ci = ["setup.cfg"] to [paths]' in fix, fix
    assert ADD_CI_COMMAND in fix, fix


def test_a_deeper_manifest_reads_the_first_grant(tmp_path):
    """A manifest below the worktree's top is offered no whole top directory
    of the manifests class: ``lib/package.json`` reads the caller's first
    grant, as on the base (red first: the hint printed ``manifests =
    ["lib/**"]``, which classes all of lib/ as manifests and refuses the
    implementer its later code — finding co-final-product-18-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    block = _refused_block(p, "lib/package.json", "vsdd-factory:implementer")
    assert 'source = ["src/**", "lib/**"]' in block.fix, block.fix
    assert "manifests" not in block.fix, block.fix


def test_a_deeper_readme_and_doc_folder_read_the_first_grant(tmp_path):
    """A readme or a docs folder below the worktree's top is likewise no
    whole top docs directory: ``lib/README.md`` and ``lib/docs/x.py`` read
    the caller's first grant, as on the base (red first: the hint printed
    ``docs = ["README.md", "CLAUDE.md", "lib/**"]`` — finding
    co-final-product-18-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    block = _refused_block(p, "lib/README.md", "vsdd-factory:implementer")
    assert 'source = ["src/**", "lib/**"]' in block.fix, block.fix
    assert "docs = [" not in block.fix, block.fix
    block = _refused_block(p, "lib/docs/x.py", "vsdd-factory:implementer")
    assert 'source = ["src/**", "lib/**"]' in block.fix, block.fix
    assert "docs = [" not in block.fix, block.fix


def test_every_detection_manifest_name_is_in_the_hints_set(tmp_path, monkeypatch):
    """Every name state/detection.py's ``_paths`` can class as
    ``manifests`` is in the hint's set: the names are read from detection
    itself — ``_paths`` asked with ``Path.is_file`` answering true, so every
    name of its own tuple is classed — and the classed set equals the rule's
    set and is not empty. The tuple is spelled in the rule only because
    detection's is local to its module, and a name detection adds later must
    not go unseen by the hint (finding co-final-product-18-C1-3; the first
    round's test spelled the nine names itself, a third copy of the list,
    and stayed green when detection's tuple gained one — measured on the
    mark 5c31f815 with ``bun.lock``: 1 passed, the rule's set lacking it).
    Nine names, measured on the cut 8ad68652 on 2026-12-06; the break adds
    one to detection's tuple, and the older break removes one from the
    rule's set."""
    from vsdd.rules.write_scopes import _MANIFEST_BASENAMES
    from vsdd.state import detection

    monkeypatch.setattr(Path, "is_file", lambda self: True)
    classed = set(detection._paths(tmp_path)["manifests"])
    assert classed, "detection classed no manifest name at all"
    assert classed == set(_MANIFEST_BASENAMES)


# --- round two: the printed line is TOML and the command one shell word -------


def _printed_line(fix: str) -> str:
    """The [paths] line the hint prints: between ``read `` and ``;
    scratch files``."""
    return fix.split(" read ", 1)[1].split("; scratch files", 1)[0]


def test_r2_a_name_that_holds_a_quote_prints_toml_and_one_shell_word(tmp_path):
    """A root file whose name holds a quote — ``it's.cfg``, ``a"b.cfg`` —
    refused for the implementer: the printed [paths] line parses as TOML,
    the printed command splits to one shell word, the command through
    ``bin/vsdd`` as a person sets the class to exactly the seeded glob and
    that name, and the Write of the file passes afterwards (finding
    co-final-product-18-C2-1; on the mark the interpolated line broke the
    TOML at ``a"b.cfg`` — Unclosed array — and the command's word ended at
    the quote of ``it's.cfg``: ``shlex.split`` answered ``No closing
    quotation``)."""
    for name in ("it's.cfg", 'a"b.cfg'):
        p = rule_projects.story_project(tmp_path)
        rule_projects.red(p)
        block = _refused_block(p, name, "vsdd-factory:implementer")
        line = _printed_line(block.fix)
        parsed = tomllib.loads(line)
        assert parsed == {"source": ["src/**", name]}, (parsed, name)
        command = _printed_command(block.fix)
        words = shlex.split(command)
        assert len(words) == 5, (words, name)
        proc = _run_bin(p.root, words[1:])
        assert proc.returncode == 0, (proc.stderr, name)
        factory = (p.root / ".factory" / "factory.toml").read_text(encoding="utf-8")
        written = tomllib.loads(factory)
        assert written["paths"]["source"] == ["src/**", name], factory
        payload = _write_payload(p, name, "vsdd-factory:implementer")
        code, _out, err = helpers.run_hook(
            payload, "gate", entries=(ROW,), env=base_env(p.root)
        )
        assert code == 0, (name, code, err)


def test_r2_a_name_outside_the_bmp_prints_toml(tmp_path):
    """A root file whose name holds a character outside the Basic
    Multilingual Plane — 😀.cfg — and one outside ASCII — café.cfg —
    refused for the implementer: the printed [paths] line parses as TOML to
    the name itself, not to the surrogate-pair escape a default
    ``json.dumps`` writes, which TOML refuses; the printed command splits
    to one shell word and sets the class through ``bin/vsdd`` as a person,
    and the Write of the file passes afterwards (finding
    co-final-product-18-r2-C1-4; on the mark 😀.cfg printed
    "\\ud83d\\ude00.cfg", tomllib answered 'Escaped character is not a
    Unicode scalar value', the command through ``bin/vsdd`` exited 2, and
    the Write stayed unclassified — break row O12 puts ``ensure_ascii``
    back)."""
    for name in ("😀.cfg", "café.cfg"):
        p = rule_projects.story_project(tmp_path)
        rule_projects.red(p)
        block = _refused_block(p, name, "vsdd-factory:implementer")
        line = _printed_line(block.fix)
        parsed = tomllib.loads(line)
        assert parsed == {"source": ["src/**", name]}, (parsed, name)
        command = _printed_command(block.fix)
        words = shlex.split(command)
        assert len(words) == 5, (words, name)
        proc = _run_bin(p.root, words[1:])
        assert proc.returncode == 0, (proc.stderr, name)
        factory = (p.root / ".factory" / "factory.toml").read_text(encoding="utf-8")
        written = tomllib.loads(factory)
        assert written["paths"]["source"] == ["src/**", name], factory
        payload = _write_payload(p, name, "vsdd-factory:implementer")
        code, _out, err = helpers.run_hook(
            payload, "gate", entries=(ROW,), env=base_env(p.root)
        )
        assert code == 0, (name, code, err)


def test_r2_the_add_branch_prints_toml_and_one_shell_word(tmp_path):
    """The add branch — a key that holds a bare string — for a name that
    holds a quote: the printed add line parses as TOML and the printed
    command splits to one shell word (finding co-final-product-18-r2-C1-4;
    the branch's two quotings reached no test before — break rows O13 and
    O14 put the plain interpolations back, the line that is no TOML at
    ``a"b.cfg`` and the command that is no one shell word at
    ``it's.cfg``)."""
    from vsdd.config import Config
    from vsdd.rules.write_scopes import _unclassified_fix

    for name in ("it's.cfg", 'a"b.cfg'):
        p = rule_projects.story_project(tmp_path)
        rule_projects.red(p)

        class _Holder:
            root = p.root
            config = Config({"schema": 1, "paths": {"ci": "setup.cfg"}})

        class _Grant:
            cls = "ci"
            method = ""
            create = False

        fix = _unclassified_fix(Path(p.worktree / name), _Holder(), [_Grant()])
        printed = fix.split("Ask the person to add ", 1)[1].split(" to [paths]", 1)[0]
        parsed = tomllib.loads(printed)
        assert parsed == {"ci": [name]}, (parsed, name)
        words = shlex.split(_printed_command(fix))
        assert len(words) == 5, (words, name)

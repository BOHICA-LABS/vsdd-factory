"""Package K3a lint: the preview skill's files, held to the plan (F5).

Tests 1 to 6 of plan preview.md section 7. No test here starts Node: CI's
`static` job lacks it. The heavier behaviour lives in tests/unit.

- frontmatter: the four keys exactly, name = folder, roster `person`, both
  files within 150 lines (L-SKILL);
- words: every plugin path named exists, `preview` is the one skill name,
  no dead word (L-DEAD), no cross-reference to a file that is not there
  (L-XREF);
- file_list: the folder holds exactly the planned files, none outsized;
- lock: exact dependency versions, no scripts, the lock npm-generated;
- no_remote: no remote URL but the npm registry, the loopback and the W3C;
- guide_classes: every class the guide's samples use is a selector of the
  frame.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

from vsdd.frontmatter import split as frontmatter_split

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
K = PLUGIN / "skills" / "preview"
ROSTER = Path(__file__).resolve().parent / "roster.toml"

sys.path.insert(0, str(PLUGIN / "py"))

EXPECTED_FILES = [
    "SKILL.md",
    "app/lib/install.mjs",
    "app/lib/paths.mjs",
    "app/lib/rules.mjs",
    "app/lib/ws.mjs",
    "app/package-lock.json",
    "app/package.json",
    "app/preview.mjs",
    "app/server.mjs",
    "app/web/frame.html",
    "app/web/helper.js",
    "app/web/notice.html",
    "app/web/viewer.html",
    "app/web/viewer.js",
    "guide.md",
]

ALLOWED_REMOTE_HOSTS = {"registry.npmjs.org", "127.0.0.1", "localhost", "www.w3.org"}

FRONTMATTER_KEYS = {
    "name": "preview",
    "description": (
        "Starts or stops the local preview server that shows mockups and "
        "diagrams in a browser while designing."
    ),
    "disable-model-invocation": True,
    "argument-hint": "<start or stop>",
}


def test_frontmatter():
    text = (K / "SKILL.md").read_text(encoding="utf8")
    meta, _body = frontmatter_split(text)
    assert meta == FRONTMATTER_KEYS, f"frontmatter is not exactly the planned four keys: {meta}"
    assert meta["name"] == K.name, "the skill's name is not its folder's"
    # PyYAML agrees with the plugin's splitter on the same text (plan 4).
    import yaml

    fenced = text.split("---", 2)[1]
    assert yaml.safe_load(fenced) == meta, "PyYAML reads the frontmatter differently"
    roster = tomllib.loads(ROSTER.read_text(encoding="utf8"))
    assert roster["skills"]["preview"] == "person", "roster must name preview = person"
    for name in ("SKILL.md", "guide.md"):
        count = sktxt_lines(K / name)
        assert count <= 150, f"{name} is {count} lines, over the 150-line budget"


def sktxt_lines(path: Path) -> int:
    return len(path.read_text(encoding="utf8").splitlines())


def text_files_of_k() -> list[Path]:
    """Every text file of K: the plan's words cover the folder, not two
    files of it."""
    return sorted(
        path
        for path in K.rglob("*")
        if path.is_file() and path.suffix in {".md", ".mjs", ".js", ".json", ".html", ".css"}
    )


def test_words():
    for path in text_files_of_k():
        name = str(path.relative_to(K))
        text = path.read_text(encoding="utf8")
        for plugin_path in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9/._-]+)", text):
            assert (PLUGIN / plugin_path).is_file(), (
                f"{name} names a file the plugin does not ship: {plugin_path}"
            )
        skill_names = set(re.findall(r"vsdd-factory:([a-z-]+)", text))
        assert skill_names <= {"preview"}, f"{name} names other skills: {skill_names - {'preview'}}"
        commands = set(re.findall(r"(?<![-:/\w])vsdd ([a-z-]+)", text))
        assert not commands, f"{name} runs vsdd subcommands, which a skill does not: {commands}"
        for dead in (
            "visual-companion",
            "brainstorm",
            "$ARGUMENTS",
            ".lobster",
            "state-manager",
            "factory-dispatcher",
            "hooks-registry",
            "openclaw",
            "dark-factory",
        ):
            assert dead not in text, f"{name} carries the dead word {dead!r}"


def test_file_list():
    present = sorted(
        str(path.relative_to(K)) for path in K.rglob("*") if path.is_file()
    )
    assert present == EXPECTED_FILES, (
        f"the skill folder holds files beyond the plan (or misses some): "
        f"extra={sorted(set(present) - set(EXPECTED_FILES))} "
        f"missing={sorted(set(EXPECTED_FILES) - set(present))}"
    )
    for name in EXPECTED_FILES:
        size = (K / name).stat().st_size
        assert size <= 256 * 1024, f"{name} is {size} bytes, over 256 KB"


def test_lock():
    package = json.loads((K / "app" / "package.json").read_text(encoding="utf8"))
    assert package["name"] == "vsdd-factory-preview"
    assert package["version"] == "1.0.0"
    assert package["private"] is True
    assert package["type"] == "module"
    assert package["engines"] == {"node": ">=20"}
    assert package["dependencies"] == {
        "@excalidraw/excalidraw": "0.17.6",
        "react": "18.3.1",
        "react-dom": "18.3.1",
    }
    assert "scripts" not in package, "the app has no build step and no scripts"

    lock = json.loads((K / "app" / "package-lock.json").read_text(encoding="utf8"))
    assert lock["lockfileVersion"] == 3
    packages = {key: value for key, value in lock["packages"].items() if key}
    assert sorted(packages) == [
        "node_modules/@excalidraw/excalidraw",
        "node_modules/js-tokens",
        "node_modules/loose-envify",
        "node_modules/react",
        "node_modules/react-dom",
        "node_modules/scheduler",
    ]
    for name, entry in packages.items():
        assert entry["resolved"].startswith("https://registry.npmjs.org/"), name
        assert entry["integrity"].startswith("sha512-"), name


def test_no_remote():
    for path in sorted(K.rglob("*")):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf8")
        for url in re.findall(r"https?://[A-Za-z0-9.-]+", text):
            host = url.split("//", 1)[1]
            assert host in ALLOWED_REMOTE_HOSTS, f"{path.name} reaches {url}"


def test_guide_classes():
    guide = (K / "guide.md").read_text(encoding="utf8")
    frame = (K / "app" / "web" / "frame.html").read_text(encoding="utf8")
    blocks = re.findall(r"```html\n(.*?)```", guide, flags=re.DOTALL)
    assert blocks, "the guide has no HTML samples"
    for block in blocks:
        for classes in re.findall(r'class="([^"]+)"', block):
            for klass in classes.split():
                escaped = re.escape(klass)
                assert re.search(rf"\.{escaped}\b", frame), (
                    f"guide sample class .{klass} is no selector of frame.html"
                )


CORPUS = NEXT / "tests" / "hooks" / "cases" / "ordinary-commands.toml"


def skill_command_lines() -> list[str]:
    """The fenced lines of SKILL.md, verbatim."""
    text = (K / "SKILL.md").read_text(encoding="utf8")
    blocks = re.findall(r"```bash\n(.*?)```", text, flags=re.DOTALL)
    assert len(blocks) == 1, "SKILL.md holds exactly one fenced block"
    lines = [line for line in blocks[0].strip().split("\n") if line.strip()]
    assert len(lines) == 3, "the fenced block ships three commands"
    return lines


def test_corpus_rows_match_skill():
    """WR-preview-12: the corpus's ``preview-*-skill`` rows are exactly the
    commands SKILL.md ships, with the two paths the runner substitutes
    written through the corpus's own placeholders ({plugin}, {tmp}). The
    rule table is thus measured against the very text the session runs,
    by tests/hooks/test_ordinary_commands.py. The trunk's seam-1 rows
    (``preview-<verb>``, the corpus is an additive file) keep their own
    text and are not this test's subject."""
    corpus = tomllib.loads(CORPUS.read_text(encoding="utf8"))["entry"]
    rows = {entry["name"]: entry for entry in corpus}
    for verb in ("start", "stop", "status"):
        line = next(line for line in skill_command_lines() if f" {verb} " in line)
        expected = line.replace("${CLAUDE_PLUGIN_ROOT}", "{plugin}").replace(
            "${CLAUDE_PLUGIN_DATA}", "{tmp}/plugin-data"
        )
        row = rows[f"preview-{verb}-skill"]
        assert row["command"] == expected, (verb, row["command"], expected)
        assert row["caller"] == "", "the main session runs the skill's commands"
        assert row["where"] == "root", "the skill runs from the project root"

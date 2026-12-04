"""The flags story sample: the tally sample behind a feature flag, the one
sample-based builder of the ``test_flags_story_*`` tests (plan
widen/wave-3/flags-story.md section 2). Built on
``story_ready.make_project(product=...)`` and ``gate_project``'s
``commit_story`` and ``run_gate``.

``product`` is the callable the builder hands to
``story_ready.make_project(product=)``: the e2e tally sample plus an
interface module (``src/flagwire.py``), a definitions file (``src/flagdefs.py``)
and a suite setup reading the override variable (``tests/flag_setup.py``),
with the sample's ``[paths]`` widened by ``src/**``. The records, the story's
``flag`` key and the ``[flags]`` tables are ``make_project``'s to write, so a
test asks for exactly the flag world it stands in.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from . import gate_project
from . import story_ready
from ._repo import set_keys

NEXT = Path(__file__).resolve().parents[2]
SAMPLE = NEXT / "tests" / "e2e" / "sample-project"

STORY = gate_project.STORY

#: The override variable the suite setup reads (``flags.override_env``).
OVERRIDE_ENV = "TALLY_FLAG_VALUES"

#: The story's flag key and its encoded form.
KEY = "checkout_v2"

FLAGWIRE = '''"""The flag interface of the sample product: the one door to the
flag values, the door the reviews watch."""

import json
import os

OVERRIDES = {}


def load_override(variable=%r):
    """Read the override variable once, as the suite's setup does."""
    OVERRIDES.clear()
    raw = os.environ.get(variable, "")
    if raw:
        OVERRIDES.update(json.loads(raw))


def enabled(key, default=False):
    """The interface: a read of the flag ``key`` through the door."""
    if key in OVERRIDES:
        return bool(OVERRIDES[key])
    return default
''' % OVERRIDE_ENV

DEFINITIONS = '''"""The definitions file of the sample product's flag."""

checkout_v2 = False
'''

SUITE_SETUP = '''"""The suite's setup: the override variable read once, at import, and
the product's ``src`` put on the path for the test modules."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flagwire import load_override

load_override()
'''

WIRED_SOURCE = '''"""Behaviour behind the flag: the on state only."""

from flagwire import enabled


def expedited(items):
    if enabled("checkout_v2"):
        return items[:1]
    return items
'''

STUB_SOURCE = '''"""The story's source: the behaviour is not written yet."""

from flagwire import enabled


def expedited(items):
    touched = enabled("checkout_v2")  # the read behind the interface
    return items
'''

FLAGGED_TEST = '''"""The three states of the flag, one test each."""

import sys
import unittest
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flagwire import OVERRIDES
from checkout import expedited


@contextmanager
def override(values):
    OVERRIDES.update(values)
    try:
        yield
    finally:
        OVERRIDES.clear()


class TestCheckoutV2(unittest.TestCase):
    def test_flag_on_%(k)s(self):
        with override({"%(key)s": True}):
            self.assertEqual(expedited([1, 2]), [1])

    def test_ac2__flag_off_%(k)s(self):
        """AC-2: with the flag off, the behaviour that exists holds."""
        self.assertEqual(expedited([1, 2]), [1, 2])

    def test_ac2__flag_default_%(k)s(self):
        self.assertEqual(expedited([1, 2]), [1, 2])

    def test_bill_always(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''


def product(root) -> None:
    """The tally sample plus the flag interface, the definitions file and
    the suite setup: handed to ``story_ready.make_project(product=)``."""
    for name in ("tally", "tools", "tests"):
        source = SAMPLE / name
        if source.is_dir():
            shutil.copytree(source, Path(root) / name, dirs_exist_ok=True)
    (Path(root) / "src").mkdir(exist_ok=True)
    (Path(root) / "src" / "flagwire.py").write_text(FLAGWIRE, encoding="utf-8")
    (Path(root) / "src" / "flagdefs.py").write_text(DEFINITIONS, encoding="utf-8")
    (Path(root) / "tests" / "flag_setup.py").write_text(SUITE_SETUP, encoding="utf-8")
    set_keys(
        root,
        "paths",
        source=["tally/**", "tools/**", "src/**"],
        tests=["tests/**"],
    )


def make_project(tmp_path, *, story: str = STORY, flags: bool = True, flag: str = KEY,
                 **table_kwargs) -> tuple:
    """A project whose story is admitted and, with ``flags``, carries the
    ``[flags]`` tables, the flag record and the story's ``flag`` key:
    ``root, run``. ``table_kwargs`` go to ``write_flag_tables``."""
    root = story_ready.make_project(tmp_path, product=product, story=story)
    set_keys(
        root,
        "commands",
        test=f"{sys.executable} tools/junit_runner.py",
        test_report="junit:build/junit.xml",
        build="",
        lint="",
        format_check="",
        ui_check="",
        docs_check="",
    )
    if flags:
        write_flag_tables(root, **table_kwargs)
        write_flag_record(root, flag)
        give_story_flag(root, story, flag)
        _flush(root)
    env = {"HOME": str(Path(tmp_path).parent), "VSDD_CALLER": _caller(root)}
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "survey", "story", "--subject", story, "--json"],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=env,
    )
    if code != 0:
        raise AssertionError(f"survey failed ({code}): {err} {out}")
    run = json.loads(out.getvalue()).get("run_id", "")
    if not run:
        raise AssertionError(f"the survey opened no run: {out.getvalue()}")
    return root, run


def _caller(root) -> str:
    return gate_project._write_caller(root, gate_project.IMPLEMENTER, story_ready.SESSION)


def write_flag_tables(root, *, key_env=("TALLY_SOURCE_KEY",),
                      interface=("src/flagwire.py",), read_patterns=None) -> None:
    """``[flags]`` on, with the approved proposal: the person's ``enabled``
    and the survey's decision, source, patterns and doors. The interface is
    the flagwire module alone, so a read around it in another source file is
    a bypass the F-INTERFACE row sees."""
    set_keys(
        root,
        "flags",
        enabled=True,
        key_env=list(key_env),
        key_patterns=[r"TALLY_[A-Z_]+"],
        override_env=OVERRIDE_ENV,
    )
    _set_approved(
        root,
        {
            "enabled": True,
            "decision": "ADR-001",
            "source": "named",
            "standard": "none",
            "interface": list(interface),
            "read_patterns": list(read_patterns or [r'enabled\("(?P<key>[a-z0-9_]+)"']),
            "bypass_patterns": [r"OVERRIDES\[(?P<key>[a-z0-9_]+)\]"],
            "test_patterns": [r"flag_(?:on|off|default)_(?P<key>[a-z0-9_]+)"],
            "definitions": ["src/flagdefs.py"],
            "definition_patterns": [r"(?P<key>[a-z0-9_]+)\s*=\s*(?P<value>.+)"],
            "runbook": "README.md",
            "removal": "human",
        },
    )


def _set_approved(root, approved: dict) -> None:
    from vsdd.project import CONFIG_NAME

    path = Path(root) / ".factory" / CONFIG_NAME
    text = path.read_text(encoding="utf-8")
    lines = ["[flags.approved]"]
    for key, value in approved.items():
        lines.append(f"{key} = {json.dumps(value)}")
    path.write_text(text + "\n".join(lines) + "\n", encoding="utf-8")


def write_flag_record(root, key: str = KEY, **frontmatter) -> str:
    """The flag record ``key``: a real artifact of the registry's ``flag``
    kind, at the stem scheme the kind owns. Returns its path."""
    kind_dir = Path(root) / ".factory" / "stories" / "flags"
    kind_dir.mkdir(parents=True, exist_ok=True)
    stem = _encoded(key)
    lines = [
        "---",
        f'id: "{key}"',
        f'title: "Flag {key}"',
        "status: active",
        "type: boolean",
        'default: "false"',
        "origin: new",
        f"story: {gate_project.STORY}",
        "lifetime: temporary",
        "---",
        "",
        f"# {key}",
        "",
        "The sample's flag.",
        "",
    ]
    for name, value in frontmatter.items():
        lines.insert(-6, f"{name}: {value}")
    path = kind_dir / f"{stem}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return str(path)


def _encoded(key: str) -> str:
    from vsdd.flags.records import encoded_form

    return encoded_form(key)


def give_story_flag(root, story: str = STORY, flag: str = KEY, change: str = "") -> None:
    """The story's ``flag`` (and ``flag_change``) key, on the story file the
    loader reads, and the AC-2 criterion the off and default tests name."""
    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    rel = f".factory/stories/{epic}/{story}.md"
    path = Path(root) / rel
    text = path.read_text(encoding="utf-8")
    extra = f'\nflag: "{flag}"' + (f"\nflag_change: {change}" if change else "")
    if "flag:" not in text:
        text = text.replace("demo: false", f"demo: false{extra}")
    elif change and "flag_change:" not in text:
        text = text.replace(f'flag: "{flag}"', f'flag: "{flag}"\nflag_change: {change}')
    if "### AC-2" not in text:
        text += (
            "\n### AC-2 (BC-1.00.001)\n\n"
            "With the flag off, the behaviour that exists holds.\n"
        )
    path.write_text(text, encoding="utf-8")


def _flush(root) -> None:
    from vsdd.state.commits import flush

    result = flush(root, "flags story sample")
    if result["state"] not in ("committed", "clean"):
        raise AssertionError(f"the flags flush did not settle: {result}")


def worktree_of(root, story: str = STORY) -> Path:
    return gate_project.worktree_of(root, story)


def commit_story(root, files, message, story: str = STORY) -> str:
    return gate_project.commit_story(root, files, message, story)


def run_gate(root, *args, env) -> tuple:
    return gate_project.run_gate(root, *args, env=env)


def env_with(root, agent_type: str) -> dict:
    return gate_project.env_with(root, agent_type)


def red_world(root, story: str = STORY, *, key: str = KEY) -> str:
    """The story's first commit: the stub, the three state tests with the
    on test red. Returns the new head."""
    names = {"k": _encoded(key), "key": key}
    return commit_story(
        root,
        {
            "src/checkout.py": STUB_SOURCE,
            "tests/test_checkout_flags.py": FLAGGED_TEST % names,
        },
        "the story's first commit",
        story,
    )


def fixed_world(root, story: str = STORY, *, key: str = KEY) -> str:
    """The story's behaviour, written: the on test passes with the flag on."""
    return commit_story(
        root,
        {"src/checkout.py": WIRED_SOURCE},
        "the behaviour, written",
        story,
    )


def _git(tree: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {args} failed: {done.stderr}")
    return done.stdout

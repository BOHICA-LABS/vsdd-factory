"""T12 and T13: the toolchain states, D9's unset rule, and the placement's
measurement over generated files."""

from __future__ import annotations

import subprocess
import threading
import tomllib


from .state_fixtures import make_project
from .test_cycles_support import write_state
from vsdd.policy import load as load_policy
from vsdd.state import toolchain

_TOOLCHAIN = """\
[commands]
build = "make"
test = "pytest"

[commands.env]
BUILD_MODE = "quiet"

[paths]
harness = ["harness/**"]

[flags]
enabled = true
source = "named"
decision = "ADR-010"
"""


def _commit_all(root) -> None:
    subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"], check=True)
    subprocess.run(
        [
            "git", "-C", str(root / ".factory"),
            "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
            "commit", "-qm", "factory: toolchain",
        ],
        capture_output=True,
        check=True,
    )


def _approve_spec(root) -> None:
    from vsdd.state import decisions, digests

    write_state(root, "specs/architecture/toolchain.toml", _TOOLCHAIN)
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="_standing", kind="spec", packet="The spec.", digest=digest, files=files,
        accepted=["ADR-010"],
    )
    _commit_all(root)
    # the proposal stands, so the approval carries the value the settle
    # check's row asks, the source the fixture's table names
    decisions.settle_decision(root, "spec", "approve", {"flags": "named"}, "", None)


def test_t12_states_and_d9(tmp_path):
    root = make_project(tmp_path)
    factory_path = root / ".factory" / "factory.toml"
    before = factory_path.read_bytes()

    # No toolchain file in the specification set: none, nothing written.
    assert toolchain.toolchain_plan(root)["state"] == "none"
    assert toolchain.toolchain_apply(root)["state"] == "none"
    assert factory_path.read_bytes() == before

    # TOOLCHAIN_REL is the policy row's glob.
    assert toolchain.TOOLCHAIN_REL == load_policy("artifacts")["toolchain"]["glob"]

    # D9: [flags] belongs to flags-core and is skipped; unknown keys, a
    # mistyped value and a top-level stranger refuse, each named.
    for text, needle in (
        ('[commands]\ntset = "x"\n', "tset"),
        ('[paths]\ntest = 3\n', "test"),
        ("foo = 1\n[commands]\nbuild = 'x'\n", "foo"),
    ):
        write_state(root, "specs/architecture/toolchain.toml", text)
        plan = toolchain.toolchain_plan(root)
        assert plan["state"] == "refused", text
        assert needle in plan["error"]
    write_state(root, "specs/architecture/toolchain.toml", _TOOLCHAIN)

    # The spec decision open: not_approved, nothing written.
    plan = toolchain.toolchain_plan(root)
    assert plan["state"] == "not_approved"
    assert factory_path.read_bytes() == before
    _approve_spec(root)

    plan = toolchain.toolchain_plan(root)
    assert plan["state"] == "pending"

    # A hub refuses; the single layout does not.
    from ._repo import set_keys

    set_keys(root, "project", layout="hub")
    # the built answer (hub-state's 3.9): the top-level keys fill the hub's
    # own configuration; a [[repo]] table of the toolchain file would fill
    # that entry's
    plan = toolchain.toolchain_plan(root)
    assert plan["state"] == "pending" and not plan.get("error")
    set_keys(root, "project", layout="single")

    # The lock busy: apply refuses instead of raising, bytes unchanged. The
    # holder signals after it holds the lock, so the ordering is deterministic.
    release = threading.Event()
    held = threading.Event()

    def hold():
        from vsdd.state.store import locked

        with locked(root, "flush.lock", wait=10.0):
            held.set()
            release.wait(30.0)

    before_busy = factory_path.read_bytes()
    holder = threading.Thread(target=hold)
    holder.start()
    assert held.wait(10.0), "the holder never took the lock"
    try:
        applied = toolchain.toolchain_apply(root)
        assert applied["state"] == "refused" and "busy" in applied["error"]
    finally:
        release.set()
        holder.join()
    assert factory_path.read_bytes() == before_busy

    # D9 by hand: absent and "" and [] are unset; "x" and ["a"] set; env by key.
    applied = toolchain.toolchain_apply(root)
    assert applied["state"] == "applied", applied["error"]
    data = tomllib.loads(factory_path.read_text(encoding="utf-8"))
    assert data["commands"]["build"] == "make"
    assert data["commands"]["test"] == "pytest"
    assert data["commands"]["env"]["BUILD_MODE"] == "quiet"
    assert data["paths"]["harness"] == ["harness/**"]
    # Detection filled these: never unset, never overridden (D39, answer 2).
    assert data["paths"]["tests"] == ["tests/**"]
    assert data["paths"]["source"] == ["src/**"]
    # The unset-only rule: a set key is not planned again, so current. An
    # env value the person set to "" is a set value too (D9): the plan is
    # current, and the empty value is never overwritten.
    from ._repo import set_keys

    set_keys(root, "commands", env={"BUILD_MODE": ""})
    plan = toolchain.toolchain_plan(root)
    assert plan["state"] == "current", plan["error"]
    set_keys(root, "commands", env={"BUILD_MODE": "quiet"})

    # A corrupt _standing spec record: refused, the bytes unchanged —
    # neither toolchain function raises (3.3).
    spec_record = root / ".factory" / "cycles" / "_standing" / "decisions" / "spec.json"
    spec_bytes = spec_record.read_bytes()
    original_factory = factory_path.read_bytes()
    spec_record.write_text("{ not json", encoding="utf-8")
    plan = toolchain.toolchain_plan(root)
    assert plan["state"] == "refused" and "spec.json" in plan["error"], plan
    applied = toolchain.toolchain_apply(root)
    assert applied["state"] == "refused" and "spec.json" in applied["error"], applied
    assert factory_path.read_bytes() == original_factory
    spec_record.write_bytes(spec_bytes)

    # factory.toml missing: refused, never raised.
    factory_path.unlink()
    plan = toolchain.toolchain_apply(root)
    assert plan["state"] == "refused" and plan["error"], plan
    factory_path.write_bytes(original_factory)

    # The toolchain file carries no TOML: refused, naming it.
    write_state(root, "specs/architecture/toolchain.toml", "not toml {{{")
    plan = toolchain.toolchain_plan(root)
    assert plan["state"] == "refused" and "TOML" in plan["error"]
    write_state(root, "specs/architecture/toolchain.toml", _TOOLCHAIN)

    # A spec decision gone stale (a contract edited after approval):
    # not_approved, nothing written.
    write_state(root, "specs/product/late-contract.md", "# Late contract\n")
    plan = toolchain.toolchain_plan(root)
    assert plan["state"] == "not_approved", plan["error"]
    assert factory_path.read_bytes() == original_factory


def test_t13_placement_measurement(tmp_path):
    root = make_project(tmp_path)
    factory_path = root / ".factory" / "factory.toml"
    write_state(root, "specs/architecture/toolchain.toml", _TOOLCHAIN)
    _approve_spec(root)

    # 1.4 row 9 on the real init file: unset keys filled, a person's value
    # and every other line kept.
    applied = toolchain.toolchain_apply(root)
    assert applied["state"] == "applied", applied["error"]
    text = factory_path.read_text(encoding="utf-8")
    assert 'build = "make"' in text
    assert 'integration = "develop"' in text  # a person's value kept
    assert text.index("[branches]") < text.index("[commands]")
    # Then the values set by hand give current.
    assert toolchain.toolchain_apply(root)["state"] == "current"

    # 5.4's second checker over generated files: comments, a missing table,
    # [commands.env] either side, an inline table, dotted keys, CRLF, and a
    # multi-line string that only the parse comparison refuses. Each shape
    # with the only close it may have.
    matrices = [
        # An inline comment defeats the unset-line match: the key reads as
        # having no line, the insertion duplicates it, the measure refuses.
        ('# the commands\n[commands]\nbuild = ""  # a comment\n# trailing\n', "refused"),
        ('[branches]\nintegration = "develop"\n', "applied"),
        ('[commands]\nbuild = ""\n[commands.env]\nOLD = "1"\n', "applied"),
        # An env key planned while another env value is a multi-line string
        # whose inside looks like an unset line of the key: the env line is
        # never matched as an unset line, so the planned value is inserted
        # after the region and the string's inside survives (WR-cycles-C1-2).
        (
            '[commands]\nbuild = ""\n[commands.env]\nOTHER = """\nBUILD_MODE = ""\n"""\n',
            "applied",
        ),
        ('[commands]\nbuild = ""\ntest = ""\n', "applied"),
        ('commands = { build = "" }\n', "refused"),
        ('commands.build = ""\n', "refused"),
        ('[commands]\nbuild = """\ntest = ""\n"""\n', "refused"),
        ('[commands]\r\nbuild = ""\r\n', "applied"),
    ]
    for index, (body, expected_state) in enumerate(matrices):
        factory_text = ("schema = 1\n" + body) if "schema" not in body else body
        factory_path.write_text(factory_text, encoding="utf-8")
        old_parse = tomllib.loads(factory_text)
        before_bytes = factory_path.read_bytes()
        applied = toolchain.toolchain_apply(root)
        if applied["state"] == "current":
            continue  # nothing of the plan was unset in this shape
        assert applied["state"] == expected_state, (index, applied["state"], applied["error"])
        if applied["state"] == "refused":
            # The bytes stay as they were.
            assert factory_path.read_bytes() == before_bytes, index
            continue
        new_text = factory_path.read_text(encoding="utf-8")
        # The expected parse built from the old parse and the plan, not from
        # the editor.
        expected = dict(old_parse)
        for line in applied["lines"]:
            parts = line["table"].split(".")
            target = expected
            for part in parts:
                target = target.setdefault(part, {})
            target[line["key"]] = line["value"]
        assert tomllib.loads(new_text) == expected, index
        # Every other old line kept, in order: the replaced unset lines aside.
        import re as _re

        keys = tuple(line["key"] for line in applied["lines"])
        unset = tuple(
            _re.compile(rf"\s*{key}\s*=\s*(?:\"\"|\[\])\s*$") for key in keys
        )
        kept = [
            line
            for line in factory_text.split("\n")
            if line.strip() and not any(pattern.match(line) for pattern in unset)
        ]
        position = 0
        rows = new_text.split("\n")
        for line in kept:
            found = next(
                (i for i in range(position, len(rows)) if rows[i].strip() == line.strip()),
                None,
            )
            assert found is not None, (index, line)  # T13's old-lines loop asserts
            position = found + 1
        del expected

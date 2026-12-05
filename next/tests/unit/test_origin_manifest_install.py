"""The install report behind ``vsdd doctor``'s ``origin.install`` row (plan
origin-manifest.md 3.1 and 3.3, tests T19 to T24).

Each row of the interface's line table is exercised whole against minimal
plugin-shaped directories (only the manifest, ``workflows/*.js`` and
``hooks/hooks.json`` are read), the report is held never to raise, the
version comparison is held to O-INSTALL's examples by hand, and the eight
cases of D36-14 run through the real ``bin/vsdd doctor --json`` of a copy of
the shipped plugin.
"""

from __future__ import annotations

import itertools
import json
import re
import shutil
import subprocess
from pathlib import Path

from vsdd.hooks import workflow_manifest as wm

from . import _doctor_support as sup
from .origin_manifest_tree import unshipped_name

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

WIRE_ENTRY = {"matcher": "Workflow",
              "hooks": [{"type": "command", "command": "sh hook"}]}


_UNSET = object()


def minimal(tmp, *, scripts=None, manifest="auto", post=_UNSET, hooks_text=None):
    """A plugin-shaped directory: the manifest, the scripts, the hooks file.

    ``post`` is the ``PostToolUse`` value (a list of wire entries; the sound
    default); ``None`` writes no file at all, and ``hooks_text`` supplies the
    file's text whole.
    """
    scripts = {"story": b"a\n"} if scripts is None else scripts
    plugin = Path(tmp) / "plugin"
    (plugin / "py" / "vsdd" / "hooks").mkdir(parents=True)
    (plugin / "workflows").mkdir(parents=True)
    for name, data in scripts.items():
        (plugin / "workflows" / f"{name}.js").write_bytes(data)
    if manifest == "auto":
        entries, _ = wm.entries_for(scripts)
        manifest = wm.render(entries)
    if manifest is not None:
        manifest_path = plugin / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        if isinstance(manifest, str):
            manifest_path.write_text(manifest, encoding="utf-8")
        else:
            manifest_path.write_bytes(manifest)
    if hooks_text is not None:
        (plugin / "hooks").mkdir(exist_ok=True)
        (plugin / "hooks" / "hooks.json").write_text(hooks_text, encoding="utf-8")
    elif post is _UNSET:
        (plugin / "hooks").mkdir(exist_ok=True)
        (plugin / "hooks" / "hooks.json").write_text(
            json.dumps({"hooks": {"PostToolUse": [WIRE_ENTRY]}}), encoding="utf-8")
    elif post is not None:
        (plugin / "hooks").mkdir(exist_ok=True)
        (plugin / "hooks" / "hooks.json").write_text(json.dumps({"hooks": {"PostToolUse": post}}),
                                                     encoding="utf-8")
    return plugin


def report(plugin, *, version="2.1.332", tested="", environ=None) -> list[wm.InstallLine]:
    return wm.install_report(plugin, claude_version=version, tested_through=tested,
                             environ=environ if environ is not None else {})


# ------------------------------------------------------------------ T19 ----


class TestLines:
    def test_manifest_lines_stand_alone(self, tmp_path):
        plugin = minimal(tmp_path, manifest=None)
        lines = report(plugin)
        assert [(one.subject, one.state) for one in lines] == [("manifest", "missing"),
                                                               ("claude-code", "unmeasured")]
        assert lines[0].text == ("workflow manifest: missing: no run can be judged shipped. "
                                 + wm.FIX)

        plugin = minimal(tmp_path / "g", manifest=b"\xff\xfe not toml")
        lines = report(plugin)
        assert [(one.subject, one.state) for one in lines] == [("manifest", "unparseable"),
                                                               ("claude-code", "unmeasured")]

        plugin = minimal(tmp_path / "e", scripts={}, manifest=None)
        (plugin / "py" / "vsdd" / "hooks" / "workflow-scripts.toml")\
            .write_text(wm.HEADER + "[scripts]\n")
        lines = report(plugin)
        assert [(one.subject, one.state) for one in lines] == [("manifest", "empty"),
                                                               ("claude-code", "unmeasured")]

    def test_script_lines(self, tmp_path):
        plugin = minimal(tmp_path, scripts={"story": b"a\n", "gone": b"g\n",
                                            "edit": b"e\n", "dead": b"d\n"})
        wm.read(plugin)
        (plugin / "workflows" / "edit.js").write_bytes(b"E\n")
        (plugin / "workflows" / "gone.js").unlink()
        (plugin / "workflows" / "alien.js").write_bytes(b"x\n")
        (plugin / "workflows" / "dead.js").unlink()
        (plugin / "workflows" / "dead.js").mkdir()
        lines = report(plugin)
        states = {(one.subject, one.state) for one in lines}
        assert ("script:story", "matches") in states
        assert ("script:edit", "differs") in states
        assert ("script:gone", "missing") in states
        assert ("script:alien", "not in the manifest") in states
        assert ("script:dead", "unreadable") in states
        by_subject = {one.subject: one for one in lines}
        assert by_subject["script:edit"].text == (f"workflow edit: differs: a run of it will be "
                                                  f"refused. {wm.FIX}")
        assert by_subject["script:story"].text == "workflow story: matches the manifest"
        assert by_subject["script:dead"].text == "workflow dead: could not be read"

    def test_wire_lines(self, tmp_path):
        for matcher in ("^Workflow$", "Workflow", None, "", "*"):
            entry = dict(WIRE_ENTRY)
            if matcher is None:
                entry.pop("matcher")
            else:
                entry["matcher"] = matcher
            plugin = minimal(tmp_path / repr(matcher), post=[entry])
            assert [(one.subject, one.state) for one in report(plugin)] == [
                ("script:story", "matches"), ("claude-code", "unmeasured")], matcher
        plugin = minimal(tmp_path / "bash", post=[dict(WIRE_ENTRY, matcher="Bash")])
        lines = [one for one in report(plugin) if one.subject == "wire"]
        assert [(one.subject, one.state) for one in lines] == [("wire", "absent")]
        assert lines[0].text == ("hooks: no PostToolUse wire for Workflow: launches are not "
                                 f"recorded. {wm.FIX}")
        empty = [dict(WIRE_ENTRY, hooks=[])]
        plugin = minimal(tmp_path / "emptyh", post=empty)
        assert [one.state for one in report(plugin) if one.subject == "wire"] == ["absent"]
        plugin = minimal(tmp_path / "noevent", hooks_text=json.dumps(
            {"hooks": {"PreToolUse": [dict(WIRE_ENTRY)]}}))
        assert [one.state for one in report(plugin) if one.subject == "wire"] == ["absent"]

    def test_wire_unreadable(self, tmp_path):
        plugin = minimal(tmp_path, post=None)
        lines = report(plugin)
        assert [(one.subject, one.state) for one in lines] == [
            ("script:story", "matches"), ("wire", "unreadable"),
            ("claude-code", "unmeasured")]
        assert lines[1].text == f"hooks: hooks/hooks.json could not be read. {wm.FIX}"
        broken = minimal(tmp_path / "b", hooks_text="{not json")
        wire = [one for one in report(broken) if one.subject == "wire"]
        assert [one.state for one in wire] == ["unreadable"]
        for number, document in enumerate((
                '{"hooks": 3}',
                "{}",
                '{"hooks": {"PostToolUse": 3}}',
                '{"hooks": {"PostToolUse": [3]}}',
                '{"hooks": {"PostToolUse": [{"matcher": 3, "hooks": [1]}]}}',
        )):
            plugin = minimal(tmp_path / f"s{number}", hooks_text=document)
            wire = [one for one in report(plugin) if one.subject == "wire"]
            assert [one.state for one in wire] == ["unreadable"], document

    def test_variable_lines(self, tmp_path):
        plugin = minimal(tmp_path)
        base = report(plugin, environ={})
        assert base == report(plugin, environ={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "0"})
        # the empty string is set and was never measured: it is not unset
        # (WR-origin-manifest-9, item 97 names unset, 0 and 1 alone)
        lines = report(plugin, environ={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": ""})
        assert [(one.subject, one.state) for one in lines] == [
            ("script:story", "matches"), ("claude-code", "unmeasured"),
            ("session-records", "unmeasured")]
        assert "is ''" in lines[-1].text
        lines = report(plugin, environ={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"})
        assert [(one.subject, one.state) for one in lines] == [
            ("script:story", "matches"), ("claude-code", "unmeasured"),
            ("session-records", "off")]
        assert "Unset it" in lines[-1].text
        lines = report(plugin, environ={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "yes"})
        assert [(one.subject, one.state) for one in lines] == [
            ("script:story", "matches"), ("claude-code", "unmeasured"),
            ("session-records", "unmeasured")]

    def test_line_order(self, tmp_path):
        plugin = minimal(tmp_path, manifest=b"\xff\xfe", post=[dict(WIRE_ENTRY, matcher="Bash")])
        lines = report(plugin, environ={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"})
        assert [one.subject for one in lines] == ["manifest", "wire", "claude-code",
                                                 "session-records"]
        plugin = minimal(tmp_path / "full", scripts={"story": b"a\n", "edit": b"e\n"})
        (plugin / "workflows" / "edit.js").write_bytes(b"E\n")
        lines = report(plugin, version="2.1.333", tested="2.1.332",
                       environ={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"})
        assert [one.subject for one in lines] == ["script:edit", "script:story", "claude-code",
                                                 "session-records"]


# ------------------------------------------------------------------ T20 ----


class TestNeverRaises:
    def test_51_inputs(self, tmp_path):
        cases = [
            Path(tmp_path) / "no-such-plugin",
            minimal(tmp_path / "a"),
            minimal(tmp_path / "b", manifest=None),
            minimal(tmp_path / "c", manifest=b""),
            minimal(tmp_path / "d", post=None),
            minimal(tmp_path / "e", scripts={}),
            minimal(tmp_path / "f", hooks_text='{"hooks": 3}'),
            minimal(tmp_path / "g", manifest=b"x" * (wm.MAX_BYTES + 1)),
        ]
        for plugin in cases:
            lines = report(plugin, environ={})
            assert isinstance(lines, list)
            for one in lines:
                assert isinstance(one, wm.InstallLine)
        broken = minimal(tmp_path / "h")
        (broken / "workflows" / "story.js").unlink()
        (broken / "workflows" / "story.js").mkdir()
        assert isinstance(report(broken), list)

    def test_a_read_fault_becomes_the_unreadable_line(self, tmp_path, monkeypatch):
        plugin = minimal(tmp_path)
        def boom(root):
            raise OSError("boom")
        monkeypatch.setattr(wm, "read", boom)
        lines = report(plugin)
        assert [(one.subject, one.state) for one in lines] == [
            ("manifest", "unreadable"), ("claude-code", "unmeasured")]


# ------------------------------------------------------------------ T21 ----


class TestVersions:
    def lines(self, tmp, running, tested):
        plugin = minimal(tmp)
        return report(plugin, version=running, tested=tested)

    def claude_code(self, tmp, running, tested):
        return [one for one in self.lines(tmp, running, tested) if one.subject == "claude-code"]

    def test_each_case_by_hand(self, tmp_path):
        assert self.claude_code(tmp_path / "a", "2.1.332", "2.1.332") == []
        assert self.claude_code(tmp_path / "b", "2.1.333", "2.1.332") != []
        assert self.claude_code(tmp_path / "c", "2.1.331", "2.1.332") == []
        assert self.claude_code(tmp_path / "d", "2.1.332 (Claude Code)", "2.1.332") == []

    def test_newer_names_both_versions(self, tmp_path):
        lines = self.claude_code(tmp_path, "2.1.333", "2.1.332")
        assert [(one.subject, one.state) for one in lines] == [("claude-code", "newer")]
        assert (lines[0].text == "Claude Code 2.1.333 is newer than 2.1.332, which this plugin "
                                 "was tested through: factory runs may be refused until a plugin "
                                 "version follows")

    def test_integers_not_strings(self, tmp_path):
        lines = self.claude_code(tmp_path, "2.10.0", "2.9.9")
        assert [one.state for one in lines] == ["newer"]

    def test_unmeasured(self, tmp_path):
        lines = self.claude_code(tmp_path / "a", "", "")
        assert [(one.subject, one.state) for one in lines] == [("claude-code", "unmeasured")]
        assert lines[0].text == "Claude Code: not compared: this plugin names no tested version"
        lines = self.claude_code(tmp_path / "b", "", "2.1.332")
        assert [(one.subject, one.state) for one in lines] == [("claude-code", "unmeasured")]
        assert lines[0].text == "Claude Code: not compared: the running version could not be read"

    def test_a_running_text_without_a_version_is_unmeasured(self, tmp_path):
        # 'x' against a tested version: not newer, and never silence
        # (WR-origin-manifest-11)
        lines = self.claude_code(tmp_path, "x", "2.1.332")
        assert [(one.subject, one.state) for one in lines] == [("claude-code", "unmeasured")]
        assert lines[0].text == "Claude Code: not compared: the running version could not be read"
        lines = self.claude_code(tmp_path / "u", "unknown (Claude Code)", "2.1.332")
        assert [one.state for one in lines] == ["unmeasured"]


# ------------------------------------------------------------------ T22 ----


class TestWording:
    def all_lines(self, tmp_path) -> list[wm.InstallLine]:
        plugin = minimal(tmp_path, scripts={"story": b"a\n", "edit": b"e\n"})
        (plugin / "workflows" / "edit.js").write_bytes(b"E\n")
        (plugin / "workflows" / "edit.js").unlink()
        lines = report(plugin, version="2.1.333", tested="2.1.332",
                       environ={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"})
        plugin = minimal(tmp_path / "manifest", manifest=None)
        (plugin / "hooks" / "hooks.json").write_text("{}")
        return lines + report(plugin)

    def test_shipped_only_as_judged_shipped(self, tmp_path):
        for line in self.all_lines(tmp_path):
            places = [at for at in range(len(line.text)) if line.text.startswith("shipped", at)]
            for at in places:
                assert line.text[max(0, at - 8):at].endswith("judged "), line.text

    def test_fix_lines_end_with_the_remedy(self, tmp_path):
        fixing = ("manifest", "wire")
        for line in self.all_lines(tmp_path):
            if line.subject in fixing or line.subject.startswith("script:") \
                    and line.state != "matches" and line.state != "unreadable":
                assert line.text.endswith(wm.FIX), line.text


# ------------------------------------------------------------------ T23 ----


class TestRealPlugin:
    def test_every_script_matches(self):
        manifest = wm.read(PLUGIN)
        for name in wm.script_files(PLUGIN):
            assert wm.script_state(PLUGIN, name, manifest) == "matches", name
        assert set(manifest.scripts) == set(wm.script_files(PLUGIN))

    def test_real_doctor_line_is_ok(self):
        from vsdd.doctor import checks_origin
        from vsdd.doctor.table import environment

        env = environment(sup.invocation(None, home=NEXT))
        lines = checks_origin.install(env)
        ok = [one for one in lines if one.id == "origin.install.script.story"]
        assert ok and ok[0].status == "ok"


# ------------------------------------------------------------------ T24 ----


def run_doctor(binary: Path, home: Path, extra: dict | None = None):
    env = sup.base_environ(home, extra)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run([str(binary), "doctor", "--json"], cwd=str(home), env=env,
                          capture_output=True, text=True, timeout=300)
    return done.returncode, done.stdout


def copy_plugin(tmp_path) -> Path:
    plugin = Path(tmp_path) / f"plugin-{next(_COPY_ORDER)}"
    shutil.copytree(PLUGIN, plugin,
                    ignore=shutil.ignore_patterns("__pycache__", ".venv"))
    return plugin


_COPY_ORDER = itertools.count()


class TestDoctorRow:
    def test_eight_cases_through_the_real_binary(self, tmp_path):
        home = sup.make_home(tmp_path)
        sup.standins(home, claude="#!/bin/sh\necho '2.1.332 (Claude Code)'\n")

        sound_code, sound_out = run_doctor(PLUGIN / "bin" / "vsdd", home)
        sound = json.loads(sound_out)
        assert sound["counts"]["fail"] == 0
        # Every script name the cases judge is read from the tree it judges:
        # a name used as present comes from wm.script_files of the copy, a
        # name used as absent is chosen absent from it
        # (widen-origin-manifest-r4-C1-1).
        present = min(wm.script_files(PLUGIN))
        sound_ids = {one["id"]: one for one in sound["checks"]
                     if one["id"].startswith("origin.install")}
        assert sound_ids[f"origin.install.script.{present}"]["status"] == "ok"
        assert sound_ids[f"origin.install.script.{present}"]["data"] == \
            {"subject": f"script:{present}", "state": "matches"}

        # P4's wire stands (WR-origin-manifest-13): the sound install shows
        # no origin.install.wire line at all, and every changed copy keeps the
        # sound copy's exit status (D36-14) with no wire line beside it.
        assert not [one for one in sound["checks"] if one["id"] == "origin.install.wire"]

        def like_sound(built, case: str) -> None:
            assert not [one for one in built["checks"] if one["id"] == "origin.install.wire"], case

        # Case: a script that differs. The script is a present name of the
        # copy, its bytes read from the copy.
        plugin = copy_plugin(tmp_path)
        differing = min(wm.script_files(plugin))
        script = plugin / "workflows" / f"{differing}.js"
        script.write_bytes(script.read_bytes() + b"\n")
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "differs")
        line = sup.find_line(built, f"origin.install.script.{differing}")
        assert line["status"] == "warn" and "differs" in line["summary"]

        # Case: a script the manifest does not name. The name is chosen
        # absent from the copy: a name the tree may ship (wave of wf-wave)
        # cannot stand for the absent one (widen-origin-manifest-r4-C1-1).
        plugin = copy_plugin(tmp_path)
        absent = unshipped_name(plugin)
        (plugin / "workflows" / f"{absent}.js").write_bytes(b"export const meta = {}\n")
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "not in the manifest")
        line = sup.find_line(built, f"origin.install.script.{absent}")
        assert line["status"] == "warn" and "not in the manifest" in line["summary"]

        # Case: a script file missing. The script is a present name of the
        # copy.
        plugin = copy_plugin(tmp_path)
        missing = min(wm.script_files(plugin))
        (plugin / "workflows" / f"{missing}.js").unlink()
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "missing")
        line = sup.find_line(built, f"origin.install.script.{missing}")
        assert line["status"] == "warn" and "missing" in line["summary"]

        # Case: no manifest at all: doctor runs to its end, no script lines.
        plugin = copy_plugin(tmp_path)
        (plugin / "py" / "vsdd" / "hooks" / "workflow-scripts.toml").unlink()
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "no manifest")
        origin_ids = [one["id"] for one in built["checks"]
                      if one["id"].startswith("origin.install")]
        assert "origin.install.manifest" in origin_ids
        assert not [one for one in origin_ids if one.startswith("origin.install.script.")]
        line = sup.find_line(built, "origin.install.manifest")
        assert line["status"] == "warn" and "missing" in line["summary"]

        # Case: a manifest tomllib refuses.
        plugin = copy_plugin(tmp_path)
        (plugin / "py" / "vsdd" / "hooks" / "workflow-scripts.toml").write_bytes(b"not [ toml")
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "unparseable")
        line = sup.find_line(built, "origin.install.manifest")
        assert line["status"] == "warn" and "unparseable" in line["summary"]

        # Case: the PostToolUse wire names another tool. The shipped
        # hooks.json holds no PostToolUse entry, so the copy writes one whose
        # matcher names Bash — the loop in _wire_state has an entry to judge,
        # and the warn line must stand (WR-origin-manifest-10).
        plugin = copy_plugin(tmp_path)
        hooks_path = plugin / "hooks" / "hooks.json"
        data = json.loads(hooks_path.read_text())
        data["hooks"]["PostToolUse"] = [
            {"matcher": "Bash", "hooks": [{"type": "command", "command": "true"}]}]
        hooks_path.write_text(json.dumps(data))
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        line = sup.find_line(built, "origin.install.wire")
        assert line["status"] == "warn" and "no PostToolUse wire" in line["summary"]

        # Beside it: a copy whose entry names Workflow shows no wire line at
        # all, through the real binary (the sound case flips with P4's wiring,
        # WR-origin-manifest-13).
        plugin = copy_plugin(tmp_path)
        hooks_path = plugin / "hooks" / "hooks.json"
        data = json.loads(hooks_path.read_text())
        data["hooks"]["PostToolUse"] = [dict(WIRE_ENTRY)]
        hooks_path.write_text(json.dumps(data))
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        assert not [one for one in built["checks"] if one["id"] == "origin.install.wire"]

        # Case: the running Claude Code is newer than TESTED_THROUGH. The
        # rewrite is by a pattern that takes any value the line holds
        # (origin-proof, RP 3.2), and asserts that it changed one.
        plugin = copy_plugin(tmp_path)
        origin_check = plugin / "py" / "vsdd" / "doctor" / "checks_origin.py"
        text = origin_check.read_text()
        patched = re.sub(r'(?m)^TESTED_THROUGH = "[^"]*"$', 'TESTED_THROUGH = "2.0.0"',
                         text, count=1)
        assert patched != text
        origin_check.write_text(patched)
        code, out = run_doctor(plugin / "bin" / "vsdd", home)
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "newer")
        line = sup.find_line(built, "origin.install.claude-code")
        assert line["status"] == "warn" and "newer" in line["summary"]
        assert "2.1.332" in line["summary"] and "2.0.0" in line["summary"]

        # Case: the variable at 1, every run refused while it is, with the
        # copy at 0 beside it as the control (D36-14's eighth case,
        # WR-origin-manifest-10).
        plugin = copy_plugin(tmp_path)
        code, out = run_doctor(plugin / "bin" / "vsdd", home,
                               extra={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"})
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "variable at 1")
        line = sup.find_line(built, "origin.install.session-records")
        assert line["status"] == "warn"
        assert line["data"] == {"subject": "session-records", "state": "off"}
        code, out = run_doctor(plugin / "bin" / "vsdd", home,
                               extra={"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "0"})
        built = json.loads(out)
        assert code == sound_code
        like_sound(built, "variable at 0")
        assert not [one for one in built["checks"]
                    if one["id"].startswith("origin.install.session-records")]


# ----------------------------------------------------- the row's guard ----


class TestRowNeverRaises:
    def test_install_report_raising_is_one_unmeasured_line(self, monkeypatch):
        # The row's one broad except around install_report (5.1 as
        # WR-origin-manifest-17 records it): whatever the report raises, the
        # row answers one unmeasured line and the exit status is untouched.
        from vsdd.doctor import checks_origin
        from vsdd.doctor.table import environment

        def boom(*args, **kwargs):
            raise RuntimeError("boom")

        monkeypatch.setattr(wm, "install_report", boom)
        env = environment(sup.invocation(None, home=NEXT))
        lines = checks_origin.install(env)
        assert [(one.id, one.status) for one in lines] == [("origin.install", "unmeasured")]
        assert "RuntimeError" in lines[0].summary

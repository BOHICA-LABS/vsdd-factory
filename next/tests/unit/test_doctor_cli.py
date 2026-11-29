"""The command's paths (plan doctor.md 7, ``tc:paths``): keys, types and
exit per path of 3.1, in process and by the plugin's ``bin/vsdd``, in and
outside a project. Break: ``ok`` false on a warn.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import _doctor_support as sup

KEYS = {"state", "root", "checks", "branches", "counts", "shim", "ok"}


def unmeasured(env):
    from vsdd.doctor.table import Line

    return (Line("machine.only", "unmeasured", "not now"),)


def warned(env):
    from vsdd.doctor.table import Line

    return (Line("machine.only", "warn", "kind of"),)


def failed(env):
    from vsdd.doctor.table import Line

    return (Line("machine.only", "fail", "broken"),)


def ready_project(tmp_path) -> tuple:
    root = tmp_path / "pro j é"
    root.mkdir()
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    import subprocess

    subprocess.run(["git", "init", "-q", "-b", "develop", "."], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=t", "commit",
                    "-qm", "x", "--allow-empty"], cwd=root, check=True)
    return root


GH_LOGGED_IN = """#!/bin/sh
printf 'HTTP/2.0 200\\n\\n{"login": "octo"}\\n'
"""


@pytest.fixture
def home(tmp_path):
    out = sup.make_home(tmp_path)
    sup.standins(out, gh=GH_LOGGED_IN)
    return out


def test_keys_and_types_outside_a_project(home):
    code, out, err = sup.doctor(None, "doctor", "--json", home=home)
    assert code == 0, out + err
    built = json.loads(out)
    assert KEYS <= set(built)
    assert isinstance(built["state"], str)
    assert isinstance(built["root"], str)
    assert isinstance(built["checks"], list) and built["checks"]
    assert isinstance(built["branches"], list)
    assert isinstance(built["counts"], dict)
    assert set(built["counts"]) == {"ok", "warn", "fail", "unmeasured", "skipped"}
    assert set(built["shim"]) == {"path", "action"}
    assert built["shim"]["action"] == "none"
    for one in built["checks"]:
        assert set(one) == {"id", "section", "status", "summary", "fix", "data"}
        assert one["status"] in ("ok", "warn", "fail", "unmeasured", "skipped")


def test_counts_match_checks_and_exit_is_ok_without_fail(home):
    code, out, _err = sup.doctor(None, "doctor", "--json", home=home)
    built = json.loads(out)
    total = sum(built["counts"].values())
    assert total == len(built["checks"])
    assert built["counts"]["fail"] == 0
    assert built["ok"] is True
    assert code == 0


def test_unknown_option_exits_2(home):
    code, out, err = sup.doctor(None, "doctor", "--bogus", home=home)
    assert code == 2
    assert "--bogus" in err or "unrecognized" in err


def test_by_bin_vsdd_inside_a_project(tmp_path, home):
    root = ready_project(tmp_path)
    code, out, err = sup.doctor_binary(root, "doctor", "--json", home=home)
    assert code in (0, 1), out + err
    built = json.loads(out)
    assert built["state"] in ("ready", "partial")
    assert built["root"] == str(root)


def test_install_shim_written_then_unchanged(tmp_path, home):
    code, out, _err = sup.doctor(None, "doctor", "--install-shim", "--json", home=home)
    assert code == 0, out
    built = json.loads(out)
    assert built["checks"] == [] and built["branches"] == []
    assert built["counts"] == {"ok": 0, "warn": 0, "fail": 0, "unmeasured": 0,
                              "skipped": 0}
    assert built["shim"]["action"] == "written"
    shim = home / ".local" / "bin" / "vsdd"
    assert shim.is_file()
    code, out, _err = sup.doctor(None, "doctor", "--install-shim", "--json", home=home)
    assert json.loads(out)["shim"]["action"] == "unchanged"


def test_foreign_target_refuses_with_exit_2(tmp_path, home):
    target = home / ".local" / "bin" / "vsdd"
    target.write_text("#!/bin/sh\nrm -rf /\n", encoding="utf-8")
    code, out, err = sup.doctor(None, "doctor", "--install-shim", "--json", home=home)
    assert code == 2
    assert "not a shim this plugin wrote" in err


def test_unmeasured_alone_exits_0(home, monkeypatch):
    from vsdd.doctor import table

    def unmeasured(env):
        return (table.Line("machine.only", "unmeasured", "not now"),)

    monkeypatch.setattr(table, "CHECKS", (table.Check(
        "machine.only", "machine", "tests.unit.test_doctor_cli:unmeasured"),))
    code, out, _err = sup.doctor(None, "doctor", "--json", home=home)
    assert code == 0
    assert json.loads(out)["ok"] is True


def test_warn_leaves_the_exit_status_alone(home, monkeypatch):
    from vsdd.doctor import table

    monkeypatch.setattr(table, "CHECKS", (table.Check(
        "machine.only", "machine", "tests.unit.test_doctor_cli:warned"),))
    code, out, _err = sup.doctor(None, "doctor", "--json", home=home)
    assert code == 0
    assert json.loads(out)["ok"] is True


def test_fail_exits_1(home, monkeypatch):
    from vsdd.doctor import table

    monkeypatch.setattr(table, "CHECKS", (table.Check(
        "machine.only", "machine", "tests.unit.test_doctor_cli:failed"),))
    code, out, _err = sup.doctor(None, "doctor", "--json", home=home)
    assert code == 1
    assert json.loads(out)["ok"] is False


def test_text_carries_the_groups(home):
    code, out, _err = sup.doctor(None, "doctor", home=home)
    assert code == 0
    assert "Warnings:" in out
    assert "doctor: " in out
    assert " ok, " in out

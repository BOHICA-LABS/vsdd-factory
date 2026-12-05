"""The ingest script at a hub (the plan's 3.3): its prompts cite
``<member path>/<file>`` and ask one ``[[repo]]`` table a member in the
toolchain file; the coverage answers that form (the gate's side)."""

from __future__ import annotations

from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[
    2] / "plugins" / "vsdd-factory"


def test_prompts_cite_members_and_one_repo_table_a_member():
    script = (PLUGIN / "workflows" / "ingest.js").read_text(encoding="utf-8")
    assert "member path" in script
    assert "one [[repo]] table a member" in script


def test_coverage_answers_the_member_path_form(tmp_path):
    from vsdd.gates import gate_ingest

    root = tmp_path
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text(
        'schema = 1\n[project]\nname = "cross"\n\n[paths]\n'
        'source = ["src/**"]\n', encoding="utf-8")
    (root / ".factory" / "analysis" / "codebase").mkdir(parents=True)
    (root / ".factory" / "analysis" / "codebase" / "map.md").write_text(
        "See `repos/api/src/app.py`.\n")
    (root / "repos" / "api" / "src").mkdir(parents=True)
    (root / "repos" / "api" / "src" / "app.py").write_text("VALUE = 1\n")
    import subprocess

    subprocess.run(["git", "-C", str(root / "repos" / "api"), "init", "-q"],
                   check=True)
    subprocess.run(["git", "-C", str(root / "repos" / "api"), "add", "-A"],
                   check=True)
    subprocess.run(
        ["git", "-C", str(root / "repos" / "api"), "-c",
         "user.email=factory@example.test", "-c", "user.name=Factory",
         "commit", "-qm", "seed"],
        check=True, capture_output=True)
    head = subprocess.run(
        ["git", "-C", str(root / "repos" / "api"), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()
    member = root / "repos" / "api"
    bare = gate_ingest.coverage(root, head, git_at=member)
    assert bare["total"] == 1 and bare["cited"] == 0
    prefixed = gate_ingest.coverage(root, head, git_at=member,
                                    cite_prefix="repos/api/")
    assert prefixed["cited"] == 1, prefixed
    assert prefixed["share"] == 1.0

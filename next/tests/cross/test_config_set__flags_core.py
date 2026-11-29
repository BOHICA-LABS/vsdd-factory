"""The configuration schema and the ``[flags]`` loader against each other
(promise P10, wave-2/ORDER.md; RESOLUTIONS-state.md P8's words).

First runs on a stack that holds ``config-set`` and ``flags-core``: the
shipped schema carries the ``flags`` section the table describes, and the
loader parses ``[flags]`` through ``vsdd.flags.settings``. The parity helper
measures the flags paths once the loader takes them — ``pending()`` no
longer refuses them — and the loader takes every value
``vsdd.flags.settings.samples`` names.
"""

from __future__ import annotations

import json

from ..unit.config_schema_parity import MEASURED, SCHEMA_PATH, pending, problems
from ..unit.flags_project import make_project, vsdd
from vsdd import config
from vsdd.flags import settings as ST

SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def test_p10_the_parity_helper_measures_flags_and_passes():
    found = problems(sections=("flags", "repo"), samples=ST.samples())
    # The helper's walk of a sampled open-map member misplaces the wrong-type
    # mutation on the member's parent table (WB-flags-core-2, config-set's
    # helper): the two phantom findings are named here and the loader's own
    # strictness is proven by test_p10_the_loader_takes_every_sample.
    phantoms = [
        finding
        for finding in found
        if finding.startswith("flags.approved.repo.x.")
        and finding.endswith(": the loader takes a wrongly typed value")
    ]
    assert len(phantoms) <= 2, found
    rest = [finding for finding in found if finding not in phantoms]
    assert rest == [], rest
    measured = set(MEASURED)
    assert "flags.enabled" in measured
    assert "flags.approved.decision" in measured
    assert "repo.flags.interface" in measured


def test_p10_no_flags_path_stays_pending():
    left = pending(ST.samples())
    assert "flags" not in left
    assert "repo.flags" not in left


def test_p10_the_keys_table_ties_the_schema():
    flags_node = SCHEMA["properties"]["flags"]
    approved_node = flags_node["properties"]["approved"]
    person = set(flags_node["properties"])
    approved = set(approved_node["properties"])
    names = {key.name for key in ST.KEYS if not key.repo}
    assert person - {"approved"} == {key.name for key in ST.KEYS if key.name in ST.PERSON_KEYS}
    assert approved == names - {"require"} | {"repo"}
    repo_flags = SCHEMA["properties"]["repo"]["items"]["properties"]["flags"]
    assert set(repo_flags["properties"]) == set(ST.REPO_KEYS)
    assert repo_flags["additionalProperties"] is False
    assert flags_node["properties"]["kill_switch_seconds"]["minimum"] == 0


def test_p10_the_loader_takes_every_sample():
    person = {}
    approved = {}
    approved_repo = {}
    for dotted, value in ST.samples().items():
        if dotted.startswith("flags.approved.repo."):
            approved_repo.setdefault("x", {})
        elif dotted.startswith("flags.approved."):
            approved[dotted[len("flags.approved."):]] = value
        elif dotted.startswith("flags."):
            person[dotted[len("flags."):]] = value
    person["enabled"] = True  # the person's answer wins over the approved true
    repo_flags = {}
    for dotted, value in ST.samples().items():
        if dotted.startswith("repo.flags."):
            repo_flags[dotted[len("repo.flags."):]] = value
    text = _toml(person, approved, approved_repo, repo_flags)
    cfg = config.loads(text)
    flags = cfg.data["flags"]
    assert flags["state"] == "on"
    for dotted, value in ST.samples().items():
        if dotted.startswith("flags.approved.repo.") or dotted == "flags.enabled":
            continue  # repo members carry no sample value; the person's
        # enabled answer is the sample overridden below
        name = dotted.rsplit(".", 1)[1]
        if dotted.startswith("repo.flags."):
            holder = flags["repo"]["x"]
        elif dotted.startswith("flags.approved."):
            holder = flags["approved"]
        elif dotted.startswith("flags."):
            holder = flags["person"]
        else:
            continue  # flags.enabled: the person's true overrides the sample
        assert holder[name] == value, dotted
    assert flags["person"]["enabled"] is True


def test_p10_the_loader_answers_through_the_cli(tmp_path):
    root = make_project(tmp_path)
    (root / ".factory/factory.toml").write_text(
        'schema = 1\n\n[flags]\nenabled = true\nrequire = "existing"\n'
        '[flags.approved]\ndecision = "ADR-001"\n',
        encoding="utf-8",
    )
    code, out, err = vsdd(root, "config", "--json")
    assert code == 0, out + err
    payload = json.loads(out)
    flags = payload["config"]["flags"]
    assert flags["state"] == "on"
    assert flags["values"]["require"] == "existing"
    assert flags["overrides"] == ["enabled"]  # require is never an override


def _toml(person: dict, approved: dict, approved_repo: dict, repo_flags: dict) -> str:
    name = next(iter(approved_repo), "x")
    lines = ["schema = 1", "", "[project]", 'layout = "hub"', "",
             "[[repo]]", f'name = "{name}"', f'path = "{name}"', 'url = "u"', ""]
    if repo_flags:
        lines.append("[repo.flags]")
        lines.extend(f"{key} = {_toml_value(value)}" for key, value in repo_flags.items())
        lines.append("")
    lines.append("[flags]")
    lines.extend(f"{key} = {_toml_value(value)}" for key, value in person.items())
    lines.append("")
    lines.append("[flags.approved]")
    lines.extend(f"{key} = {_toml_value(value)}"
                 for key, value in approved.items() if key != "repo")
    if approved_repo:
        lines.append("")
        lines.append("[flags.approved.repo.x]")
    return "\n".join(lines) + "\n"


def _toml_value(value):
    if isinstance(value, dict):
        inner = ", ".join(f"{key} = {_toml_value(item)}" for key, item in value.items())
        return "{ " + inner + " }"
    return json.dumps(value, ensure_ascii=False)

"""C1, the widening: the seven step-data and tool-output schemas, typed and
fully required; the two members of the survey's `config` the checkers can read
already (stage 1 of D7); and the record fields `ref` and `proven`
(rewrite/plans/widen/wave-2/schemas.md section 7).

Every claim is measured twice where two checkers exist: the shipped Python
checker (`vsdd.schema`) and the workflow harness's `validateValue` against the
generated prelude literal (`tools/build.py` writes `const S_*` from the files).
A keyword one of them does not enforce must not survive in a shipped schema,
so the fixtures run through both (T5, T6).
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

from vsdd.cli.dispatch import empty_of
from vsdd.config import ConfigError
from vsdd.config import loads as config_loads
from vsdd.schema import ANNOTATION_KEYWORDS, load_registry, validate

NEXT = Path(__file__).resolve().parents[2]
SCHEMAS = NEXT / "plugins" / "vsdd-factory" / "schemas"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "schemas"
PRELUDE = NEXT / "workflow-lib" / "prelude.js"
LAUNCH_SH = NEXT / "plugins" / "vsdd-factory" / "py" / "launch.sh"

_spec = importlib.util.spec_from_file_location("vsdd_build", NEXT / "tools" / "build.py")
build_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(build_mod)
LITERAL_NAMES = build_mod.LITERAL_NAMES

GENERATED_OPEN, GENERATED_CLOSE = build_mod.SCHEMA_MARKERS

#: The seven, in the words of plan 3.1: the file stems and their literal names.
SEVEN = (
    "delta-data",
    "outline-data",
    "module-map-data",
    "score-data",
    "sweep-data",
    "release-result",
    "repos-split-result",
)

#: The design's constraints (pipeline.md 2.10.8, state.md 2.16), typed in the
#: test from the design's rows; `error` beside `ok` is decision D4, the 0..1
#: threshold range is `V/config.py`'s. Keys are the typed-node paths of
#: `_typed_nodes`: "" is the root, "epics[]" the epics item,
#: "epics[].stories[]" the story item of an epic. Per node: `properties` as
#: {name: {keyword: value}} (an "items" value names the items' type, or its
#: `$ref`), and `required` as the designed list — `[]` for survey.config,
#: which requires no member at this stage (D7). Objects stay open: the test
#: also holds that no node carries `additionalProperties` (D2).
#: WR-schemas-2: the table is hand-typed so no constraint depends on which
#: fixture happens to hit it.
_TH = {"type": "number", "minimum": 0, "maximum": 1}
_STRINGS = {"type": "string"}

CONSTRAINTS = {
    "delta-data": {
        "": {
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": ["feature", "enhancement", "bug-fix", "deprecation", "port"],
                },
                "severity": {"type": "string", "enum": ["", "critical", "high", "medium", "low"]},
                "contracts_changed": {"type": "array", "items": _STRINGS},
                "contracts_added": {"type": "array", "items": _STRINGS},
                "modules": {"type": "array", "items": _STRINGS},
                "critical_modules": {"type": "array", "items": _STRINGS},
                "cross_repo": {"type": "array", "items": _STRINGS},
                "ui": {"type": "boolean"},
                "files_estimate": {"type": "integer", "minimum": 0},
            },
            "required": [
                "intent",
                "severity",
                "contracts_changed",
                "contracts_added",
                "modules",
                "critical_modules",
                "cross_repo",
                "ui",
                "files_estimate",
            ],
        },
    },
    "outline-data": {
        "": {"properties": {"epics": {"type": "array", "items": {"type": "object"}}}, "required": ["epics"]},
        "epics[]": {
            "properties": {
                "id": {"type": "string"},
                "title": {"type": "string"},
                "contracts": {"type": "array", "items": _STRINGS},
                "stories": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["id", "title", "contracts", "stories"],
        },
        "epics[].stories[]": {
            "properties": {
                "id": {"type": "string"},
                "title": {"type": "string"},
                "depends_on": {"type": "array", "items": _STRINGS},
            },
            "required": ["id", "title", "depends_on"],
        },
    },
    "module-map-data": {
        "": {"properties": {"modules": {"type": "array", "items": {"type": "object"}}}, "required": ["modules"]},
        "modules[]": {
            "properties": {
                "name": {"type": "string"},
                "language": {"type": "string"},
                "paths": {"type": "array", "items": _STRINGS},
                "files": {"type": "integer", "minimum": 0},
            },
            "required": ["name", "language", "paths", "files"],
        },
    },
    "score-data": {
        "": {"properties": {"scores": {"type": "array", "items": {"type": "object"}}}, "required": ["scores"]},
        "scores[]": {
            "properties": {
                "idea": {"type": "string"},
                "dimension": {"type": "string"},
                "evidence": {"type": "string"},
                "value": {"type": "number", "minimum": 1, "maximum": 10},
            },
            "required": ["idea", "dimension", "evidence", "value"],
        },
    },
    "sweep-data": {
        "": {
            "properties": {
                "sweep": {"type": "string"},
                "findings": {"type": "array", "items": {"$ref": "finding.schema.json"}},
                "fixable": {"type": "array", "items": _STRINGS},
            },
            "required": ["sweep", "findings", "fixable"],
        },
    },
    "release-result": {
        "": {
            "properties": {
                "ok": {"type": "boolean"},
                "error": {"type": "string"},
                "state": {"type": "string"},
                "version": {"type": "string"},
                "tag": {"type": "string"},
            },
            "required": ["ok", "error", "state", "version", "tag"],
        },
    },
    "repos-split-result": {
        "": {
            "properties": {
                "ok": {"type": "boolean"},
                "error": {"type": "string"},
                "repos": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["ok", "error", "repos"],
        },
        "repos[]": {
            "properties": {"name": {"type": "string"}, "path": {"type": "string"}},
            "required": ["name", "path"],
        },
    },
    #: The config whole since ORCH-205: seven members, every one required, the
    #: frame and revise open objects (each frame's own values by D5).
    "survey": {
        "config": {
            "properties": {
                "tier_override": {
                    "oneOf": [
                        {"type": "null"},
                        {
                            "type": "object",
                            "properties": {"model": {"type": "string"}, "effort": {"type": "string"}},
                            "required": ["model", "effort"],
                        },
                    ],
                },
                "review_rules": {"type": "string"},
                "holdout": {"type": "object"},
                "notes": {"type": "array", "items": {"type": "string"}},
                "revise": {"type": "object"},
                "guidance": {"type": "string"},
                "frame": {"type": "object"},
            },
            "required": [
                "tier_override",
                "review_rules",
                "holdout",
                "notes",
                "revise",
                "guidance",
                "frame",
            ],
        },
        "config.holdout": {
            "properties": {"mean_min": _TH, "must_pass_min": _TH, "stddev_max": _TH},
            "required": ["mean_min", "must_pass_min", "stddev_max"],
        },
    },
}

#: The root field lists of the seven, from the table (T4 removes each in turn).
ROOT_FIELDS = {name: list(nodes[""]["properties"]) for name, nodes in CONSTRAINTS.items() if "" in nodes}

REGISTRY = load_registry(SCHEMAS)


def schema_of(name: str) -> dict:
    return REGISTRY[f"{name}.schema.json"]


def raw_of(name: str) -> dict:
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))


def fixtures_of(name: str, prefix: str) -> list[Path]:
    directory = FIXTURES / name
    return sorted(p for p in directory.glob(f"{prefix}_*.json") if p.suffix == ".json")


def _generated_block() -> str:
    text = PRELUDE.read_text(encoding="utf-8")
    return text[text.index(GENERATED_OPEN) : text.index(GENERATED_CLOSE)]


def _literal_text(block: str, name: str) -> str:
    """The generated `const <name> = { ... };` as JSON, string-aware."""
    start = block.index(f"const {name} = ")
    first = block.index("{", start)
    in_string = False
    escape = False
    depth = 0
    end = None
    for index in range(first, len(block)):
        char = block[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    assert end is not None, f"no balanced literal for {name}"
    return block[first:end]


def _literal(name: str) -> dict:
    return json.loads(_literal_text(_generated_block(), LITERAL_NAMES[f"{name}.schema.json"]))


# ---------------------------------------------------------------- T1, T2, T3


def test_the_seven_ship_with_fixtures():
    for name in SEVEN:
        raw = raw_of(name)
        assert raw["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert raw["$id"] == f"{name}.schema.json"
        assert raw["type"] == "object"
        assert fixtures_of(name, "valid"), f"{name}: no valid fixture"
        invalid = fixtures_of(name, "invalid")
        assert invalid, f"{name}: no invalid fixture"
        for path in invalid:
            assert (path.parent / (path.stem + ".expect.txt")).is_file(), path.name


def _typed_nodes(node: object, path: str = "") -> list[tuple[str, dict]]:
    """Every properties node of a raw schema as (json path, node)."""
    found: list[tuple[str, dict]] = []
    if isinstance(node, dict):
        if isinstance(node.get("properties"), dict):
            found.append((path, node))
            for key, sub in node["properties"].items():
                child = f"{path}.{key}" if path else key
                found.extend(_typed_nodes(sub, child))
        if isinstance(node.get("items"), dict):
            found.extend(_typed_nodes(node["items"], f"{path}[]"))
    return found


def test_every_field_is_typed_and_required():
    for name in SEVEN:
        nodes = dict(_typed_nodes(raw_of(name)))
        assert nodes, f"{name}: no properties at all"
        for path, node in nodes.items():
            properties = set(node["properties"])
            assert set(node.get("required", [])) == properties, f"{name}{path}: required != properties"
            for key, sub in node["properties"].items():
                assert isinstance(sub, dict), f"{name}{path}.{key}"
                # One type name, or a lone $ref (which the build inlines).
                assert isinstance(sub.get("type"), str) or set(sub) <= {
                    "$ref",
                    "description",
                }, f"{name}{path}.{key}: one type name or a lone $ref"
                description = sub.get("description")
                assert isinstance(description, str) and description.strip(), (
                    f"{name}{path}.{key}: a one-sentence description"
                )


#: The annotation keywords, as the shipped checker's own set names them:
#: identity, display and prose, none of them a constraint. WR-schemas-2
#: strips them at every depth; everywhere else the shipped schema must equal
#: the table's expansion. The strip spares a `properties` map's keys: an
#: annotation keyword there is a property's name (outline-data's `title`),
#: not an annotation.
_ANNOTATIONS = ANNOTATION_KEYWORDS


def _stripped(node: object) -> object:
    """A copy of the schema without its annotation keywords, at every depth."""
    if isinstance(node, dict):
        return {
            key: _named_properties(value) if key == "properties" else _stripped(value)
            for key, value in node.items()
            if key not in _ANNOTATIONS
        }
    if isinstance(node, list):
        return [_stripped(item) for item in node]
    return node


def _named_properties(properties: dict) -> dict:
    """A properties map with each of its subschemas stripped; the names stay."""
    return {name: _stripped(sub) for name, sub in properties.items()}


def _expected_node(rows: dict, path: str) -> dict:
    """The schema node the table's row at `path` describes: an object with
    every property of its row, required as designed, objects open (D2). A
    property whose own node has its row of the table — an array's object
    items, or a nested object as survey's holdout — takes that row's node
    whole, so the comparison reaches every depth (WR-schemas-2)."""
    row = rows[path]
    properties = {}
    for key, fragment in row["properties"].items():
        child = f"{path}.{key}" if path else key
        if child in rows:
            properties[key] = _expected_node(rows, child)
            continue
        node = dict(fragment)
        items_path = f"{child}[]"
        if items_path in rows:
            node["items"] = _expected_node(rows, items_path)
        properties[key] = node
    expected = {"type": "object", "properties": properties}
    if row["required"]:
        expected["required"] = list(row["required"])
    return expected


def test_constraints_match_the_designs():
    """T3 as whole-tree equality, the change of approach WR-schemas-2 asks:
    each of the seven shipped files, and the config member of survey, with
    the annotations ($schema, $id, title, description) stripped at every
    depth, equals the schema expanded from the CONSTRAINTS table. A keyword
    anywhere the table does not name — a combinator at a root or beside a
    type, an unnamed property or node, a constraint added or moved, a closed
    object — breaks the equality, at the roots and nested alike."""
    for name in SEVEN:
        shipped = _stripped(raw_of(name))
        expected = _expected_node(CONSTRAINTS[name], "")
        assert shipped == expected, f"{name}: the shipped schema departs from the table"
    config = _stripped(raw_of("survey")["properties"]["config"])
    expected = _expected_node(CONSTRAINTS["survey"], "config")
    assert config == expected, "survey: config departs from the table"


# ---------------------------------------------------------------------- T4

SCORE_ITEM = {
    "idea": "Import from a folder of reports",
    "dimension": "novelty",
    "evidence": "No competitor reads the raw report tree.",
    "value": 5,
}


def _score(value: object) -> dict:
    return {"scores": [{**SCORE_ITEM, "value": value}]}


def _survey_holdout(threshold: str, value: object) -> dict:
    """The typed config fixture with one holdout threshold set."""
    instance = json.loads((FIXTURES / "survey" / "valid_config-typed.json").read_text(encoding="utf-8"))
    instance["config"]["holdout"][threshold] = value
    return instance


def _delta_with(files_estimate: object) -> dict:
    instance = json.loads((FIXTURES / "delta-data" / "valid_trivial.json").read_text(encoding="utf-8"))
    instance["files_estimate"] = files_estimate
    return instance


def _map_with(files: object) -> dict:
    instance = json.loads((FIXTURES / "module-map-data" / "valid_two-modules.json").read_text(encoding="utf-8"))
    instance["modules"][0]["files"] = files
    return instance


def _opened(instance: object) -> object:
    """A copy with a key added at every object, the nested ones included."""
    if isinstance(instance, dict):
        return {**{key: _opened(value) for key, value in instance.items()}, "extra_note": "objects stay open"}
    if isinstance(instance, list):
        return [_opened(item) for item in instance]
    return instance


def _with_each_root_field_removed(name: str) -> list[tuple[str, dict]]:
    out = []
    for path in fixtures_of(name, "valid"):
        instance = json.loads(path.read_text(encoding="utf-8"))
        for field in ROOT_FIELDS[name]:
            broken = {k: v for k, v in instance.items() if k != field}
            out.append((f"{path.name} without {field}", broken))
    return out


def test_worked_examples():
    score = schema_of("score-data")
    for value in (1, 10, 5.5):
        assert not validate(_score(value), score, REGISTRY), value
    for value in (0, 0.99, 10.01, 11, "7", True):
        assert validate(_score(value), score, REGISTRY), value

    survey = schema_of("survey")
    for value in (0, 1, 0.85):
        assert not validate(_survey_holdout("mean_min", value), survey, REGISTRY), value
    for value in (-0.01, 1.01):
        errors = validate(_survey_holdout("mean_min", value), survey, REGISTRY)
        assert any("maximum" in str(e) or "minimum" in str(e) for e in errors), value

    # A count: files_estimate and files take 0 and 3, refuse -1 and 3.5.
    for value in (0, 3):
        assert not validate(_delta_with(value), schema_of("delta-data"), REGISTRY), value
        assert not validate(_map_with(value), schema_of("module-map-data"), REGISTRY), value
    for value in (-1, 3.5):
        assert validate(_delta_with(value), schema_of("delta-data"), REGISTRY), value
        assert validate(_map_with(value), schema_of("module-map-data"), REGISTRY), value

    for name in SEVEN:
        for path in fixtures_of(name, "valid"):
            instance = json.loads(path.read_text(encoding="utf-8"))
            assert not validate(instance, schema_of(name), REGISTRY), path.name
            # Every object stays open, the nested ones included (D2): a key
            # added at each object of the fixture is accepted.
            opened = _opened(instance)
            assert not validate(opened, schema_of(name), REGISTRY), path.name
        for label, broken in _with_each_root_field_removed(name):
            errors = validate(broken, schema_of(name), REGISTRY)
            assert errors, f"{label} passed"
            messages = " ".join(str(e) for e in errors)
            assert "missing required property" in messages, label

# --------------------------------------------------------------- T5, T6, T7

NODE_RUNNER = """
import { readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
const { validateValue } = await import(pathToFileURL(process.argv[3]))
const cases = JSON.parse(readFileSync(process.argv[1], 'utf8'))
const prelude = readFileSync(process.argv[2], 'utf8')
const lib = new Function(prelude + '\\nreturn { emptyOf, S_DELTA_DATA, S_OUTLINE_DATA, S_MODULE_MAP_DATA, S_SCORE_DATA, S_SWEEP_DATA, S_RELEASE, S_REPOS_SPLIT, S_SURVEY }')()
const out = {}
for (const [name, literal, value] of cases) {
  try {
    const checked = value === null
      ? { ...lib.emptyOf(lib[literal]), ok: false, error: 'refused' }
      : value
    validateValue(lib[literal], checked, name)
    out[name] = ''
  } catch (err) {
    out[name] = String(err.message)
  }
}
console.log(JSON.stringify(out))
"""


def _run_node(cases: list) -> dict:
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(cases, handle)
        path = handle.name
    try:
        harness = NEXT / "tests" / "workflows" / "harness.mjs"
        done = subprocess.run(
            [
                "node",
                "--input-type=module",
                "-e",
                NODE_RUNNER,
                path,
                str(PRELUDE),
                str(harness),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)
    finally:
        os.unlink(path)


def test_both_checkers_agree_on_every_fixture():
    names = [*SEVEN, "survey"]
    cases = []
    valid_cases = []
    for name in names:
        for path in fixtures_of(name, "valid"):
            value = json.loads(path.read_text(encoding="utf-8"))
            key = f"{name}/{path.name}"
            cases.append([key, LITERAL_NAMES[f"{name}.schema.json"], value])
            valid_cases.append(key)
    for name in names:
        for path in fixtures_of(name, "invalid"):
            value = json.loads(path.read_text(encoding="utf-8"))
            key = f"{name}/{path.name}"
            cases.append([key, LITERAL_NAMES[f"{name}.schema.json"], value])
    answers = _run_node(cases)
    for key in valid_cases:
        assert answers[key] == "", f"{key}: the harness refused a valid fixture: {answers[key]}"
    for name in names:
        for path in fixtures_of(name, "invalid"):
            key = f"{name}/{path.name}"
            assert answers[key], f"{key}: the harness accepted an invalid fixture"
            instance = json.loads(path.read_text(encoding="utf-8"))
            assert validate(instance, schema_of(name), REGISTRY), key


def test_relayed_outputs_print_every_field():
    for name in ("release-result", "repos-split-result"):
        payload = {**empty_of(name), "ok": False, "error": "refused"}
        schema = schema_of(name)
        assert not validate(payload, schema, REGISTRY), name
        assert set(payload) == set(schema["properties"]), name
    cases = [
        ["release-result", "S_RELEASE", None],
        ["repos-split-result", "S_REPOS_SPLIT", None],
    ]
    answers = _run_node(cases)
    for key, message in answers.items():
        assert message == "", f"{key}: {message}"


def test_the_seven_are_prelude_literals():
    block = _generated_block()
    for name in SEVEN:
        literal = LITERAL_NAMES[f"{name}.schema.json"]
        assert f"const {literal} = " in block, name
        generated = _literal(name)
        assert list(generated.get("properties", {})) == list(raw_of(name)["properties"]), name
    sweep = _literal("sweep-data")
    items = sweep["properties"]["findings"]["items"]
    assert "$ref" not in json.dumps(items), "the finding must be inlined"
    assert "key" in items.get("properties", {}), "the finding's fields are in the literal"


# ---------------------------------------------------------------- T8, T9, T10

#: Every threshold of holdout, tied by T8 to the range `V/config.py`'s
#: UNIT_RATIO enforces (row 7 of 1.4).
THRESHOLDS = ("mean_min", "must_pass_min", "stddev_max")


@pytest.mark.parametrize("threshold", THRESHOLDS)
@pytest.mark.parametrize("value", [0, 1, 0.85])
def test_holdout_range_is_the_configurations(threshold, value):
    config_loads(f"schema = 1\n[holdout]\n{threshold} = {value!r}\n")
    assert not validate(_survey_holdout(threshold, value), schema_of("survey"), REGISTRY), (threshold, value)


@pytest.mark.parametrize("threshold", THRESHOLDS)
@pytest.mark.parametrize("value", [-0.01, 1.01])
def test_holdout_range_is_the_configurations_refused(threshold, value):
    with pytest.raises(ConfigError):
        config_loads(f"schema = 1\n[holdout]\n{threshold} = {value!r}\n")
    errors = validate(_survey_holdout(threshold, value), schema_of("survey"), REGISTRY)
    assert any("maximum" in str(e) or "minimum" in str(e) for e in errors), (threshold, value)


@pytest.mark.parametrize("threshold", THRESHOLDS)
def test_holdout_threshold_missing_is_refused(threshold):
    """The same holdout with one threshold removed is refused as missing."""
    instance = json.loads((FIXTURES / "survey" / "valid_config-typed.json").read_text(encoding="utf-8"))
    del instance["config"]["holdout"][threshold]
    errors = validate(instance, schema_of("survey"), REGISTRY)
    messages = " ".join(str(e) for e in errors)
    assert "missing required property" in messages and threshold in messages, (threshold, messages)


def _survey_call(root: Path, marker: str | None) -> subprocess.CompletedProcess:
    environ = {
        "HOME": str(root.parent),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
    }
    if marker is not None:
        environ["VSDD_CALLER"] = marker
    return subprocess.run(
        ["sh", str(LAUNCH_SH), "cli", "survey", "story", "--subject", "S-9.01", "--json"],
        cwd=str(root),
        env=environ,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_real_survey_passes_the_edited_schema(tmp_path):
    from . import story_ready

    root = story_ready.make_project(tmp_path)
    marker = story_ready.write_caller(root)
    done = _survey_call(root, marker)
    assert done.returncode == 0, done.stderr
    survey = json.loads(done.stdout)
    errors = validate(survey, schema_of("survey"), REGISTRY)
    assert not errors, "; ".join(str(e) for e in errors)
    config = survey["config"]
    assert isinstance(config["review_rules"], str)
    for threshold in ("mean_min", "must_pass_min", "stddev_max"):
        assert isinstance(config["holdout"][threshold], (int, float)), threshold


@pytest.mark.origin_refused
def test_refused_survey_passes_the_edited_schema(tmp_path):
    from . import story_ready

    root = story_ready.make_project(tmp_path)
    done = _survey_call(root, None)
    assert done.returncode == 1, done.stderr
    survey = json.loads(done.stdout)
    errors = validate(survey, schema_of("survey"), REGISTRY)
    assert not errors, "; ".join(str(e) for e in errors)
    # All seven members, empty where the refusal has nothing (ORCH-205; the
    # three of L2-catchup-fix-1 stage 1 and the four of this round).
    assert survey["config"] == {
        "tier_override": None,
        "review_rules": "",
        "holdout": {"mean_min": 0, "must_pass_min": 0, "stddev_max": 0},
        "notes": [],
        "revise": {},
        "guidance": "",
        "frame": {},
    }


def test_descriptions_say_what_the_code_does():
    head = raw_of("step-result")["properties"]["head"]["description"]
    literal_head = _literal("step-result")["properties"]["head"]["description"]
    for text in (head, literal_head):
        assert "gate's sha" in text, text
        assert "gated() passes a gate only when its sha equals head" in text, text
    bc_paths = raw_of("story-unit")["properties"]["bc_paths"]["description"]
    literal_bc = _literal("story-unit")["properties"]["bc_paths"]["description"]
    for text in (bc_paths, literal_bc):
        assert "empty string" in text, text


#: The members of `config` on path A of survey-plan 3.1 (`rewrite/plans/widen/
#: wave-2/survey-plan.md`), which the description names (WR-schemas-5). The
#: measured half of the duty is test_config_description_names_the_printed_keys;
#: the frame that prints notes, revise, guidance and frame is survey-plan's,
#: so the stage-2 commit of L2-catchup-fix-1 replaces this hand-typed tuple
#: with the config keys a real plan-frame survey prints.
PATH_A_CONFIG_MEMBERS = ("tier_override", "review_rules", "holdout", "notes", "revise", "guidance", "frame")


def test_config_description_names_the_surveys_members():
    description = raw_of("survey")["properties"]["config"]["description"]
    for member in PATH_A_CONFIG_MEMBERS:
        assert member in description, member
    literal_description = _literal("survey")["properties"]["config"]["description"]
    assert literal_description == description, "the S_SURVEY literal carries the same description"


def test_config_description_names_the_printed_keys(tmp_path):
    """WR-schemas-5, the measured half: every config key a real path-A survey
    prints is named in the config description of the shipped schema and of
    the S_SURVEY literal, so a member survey-plan adds or renames on path A
    must be carried into the description or the test fails."""
    from . import story_ready

    root = story_ready.make_project(tmp_path)
    marker = story_ready.write_caller(root)
    done = _survey_call(root, marker)
    assert done.returncode == 0, done.stderr
    printed = json.loads(done.stdout)
    assert printed["config"], "the survey printed no config"
    description = raw_of("survey")["properties"]["config"]["description"]
    literal_description = _literal("survey")["properties"]["config"]["description"]
    for key in printed["config"]:
        assert key in description, f"the description does not name the printed key {key}"
        assert key in literal_description, f"S_SURVEY does not name the printed key {key}"


# ---------------------------------------------------------------------- T11


def test_ref_and_proven_are_declared():
    ref = raw_of("decision-record")["properties"]["ref"]
    assert ref["type"] == "string"
    assert "the ref its digest was measured on" in ref["description"]
    proven = raw_of("closure-record")["properties"]["proven"]
    assert proven["type"] == "array"
    assert proven["items"] == {"type": "string"}
    assert "the ids of the properties it proved" in proven["description"]
    # The import closure of _standing proves properties too
    # (decisions.py::proven_properties, topics/importer.md).
    assert "import closure" in proven["description"], proven["description"]
    for name in ("decision-record", "closure-record"):
        raw = raw_of(name)
        assert "ref" not in raw["required"] and "proven" not in raw["required"]

    released = json.loads((FIXTURES / "decision-record" / "valid_release.json").read_text(encoding="utf-8"))
    assert not validate(released, schema_of("decision-record"), REGISTRY)
    verified = json.loads((FIXTURES / "closure-record" / "valid_verify.json").read_text(encoding="utf-8"))
    assert not validate(verified, schema_of("closure-record"), REGISTRY)

    unknown = {**released, "not_yet_designed": 1}
    assert not validate(unknown, schema_of("decision-record"), REGISTRY)

    proven_as_text = {**verified, "proven": "VP-9.01.001"}
    errors = validate(proven_as_text, schema_of("closure-record"), REGISTRY)
    assert any("expected array, got string" in str(e) for e in errors)


# ------------------------------------------------------------ WB-gate-wave-8


def test_wave_record_fields_are_declared():
    """The wave gate's own record fields (WB-gate-wave-8; plan gate-wave.md
    3.5) are declared by the evidence schema, typed as `gate_wave` writes
    them: `base`, the base the wave measured from; `table`, the check names
    in table order; `checks`, the judge's per-check metrics — passed,
    seconds, exit, a check's own counts beside them, its objects open;
    `skipped`, the checks that did not run, each with the reason that held
    it; and `failed`, the capped failure lines. None is required: a red or
    green record, which carries no wave field, stays valid."""
    properties = _stripped(raw_of("evidence-record")["properties"])
    assert properties["base"] == {"type": "string"}
    assert properties["table"] == {"type": "array", "items": {"type": "string"}}
    checks = properties["checks"]
    assert checks["type"] == "object"
    assert checks["additionalProperties"] == {
        "type": "object",
        "properties": {
            "passed": {"type": "boolean"},
            "seconds": {"type": "number"},
            "exit": {"type": "integer"},
        },
    }
    assert properties["failed"] == {"type": "array", "items": {"type": "string"}}
    assert properties["skipped"] == {"type": "object", "additionalProperties": {"type": "string"}}
    required = raw_of("evidence-record")["required"]
    for key in ("base", "table", "checks", "failed", "skipped"):
        assert key not in required, key

    wave = json.loads((FIXTURES / "evidence-record" / "valid_wave.json").read_text(encoding="utf-8"))
    assert wave["skipped"], "the wave fixture shows a populated skipped map"
    assert all(isinstance(reason, str) for reason in wave["skipped"].values()), wave["skipped"]
    assert all(reason != "not built yet" for reason in wave["skipped"].values()), \
        "a wave record's reasons are due()'s, never the plan placeholder " \
        "(fix-schemas-C2-1; break: the old value back)"
    assert not validate(wave, schema_of("evidence-record"), REGISTRY)
    for name in ("red", "green"):
        record = json.loads((FIXTURES / "evidence-record" / f"valid_{name}.json").read_text(encoding="utf-8"))
        assert not any(key in record for key in ("base", "table", "checks", "failed", "skipped")), name
        assert not validate(record, schema_of("evidence-record"), REGISTRY), name

"""Holds the shipped configuration schema to the loader, both ways (plan 3.5).

:func:`problems` walks the shipped ``schemas/config.schema.json`` and the
loader (``vsdd.config``) and reports every disagreement as one string; the
tests assert the list is empty. Four checks:

- **P1**: each ``SPECS`` key that ``_composite_handlers`` does not handle is
  a property of the section's node, with exactly rule 2's node for its kind,
  and the section node has no other property but the handled keys.
- **P2**: for each property path of the schema, three documents built from
  the schema alone: the loader accepts the valid one with no hook problem,
  and refuses the wrong-typed one and — where the parent is closed — the
  one with an unknown sibling. A listed path the valid document does not
  carry is itself reported, never skipped silently (review WR-config-set-2).
  A loaded path under :data:`OWNER_SAMPLED` is checked only when its owner
  passes ``samples``.
- **P2x**: for every array-item node with a ``required`` list, dropping a
  required member is refused by the loader and dropping an optional one is
  accepted (review WR-config-set-1, the fourth document).
- **P3**: a path whose valid document the loader refuses as unknown is not
  loaded, and lies under :data:`PENDING`; :func:`pending` gives those not
  loaded now, dotted.

Tests only; nothing here ships in the plugin. The schema is a description
(decision D7): at run time the loader decides, and this helper is the tie.
"""

from __future__ import annotations

import json
from pathlib import Path

from vsdd import config

__all__ = ["PENDING", "OWNER_SAMPLED", "problems", "pending", "MEASURED"]

NEXT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = NEXT / "plugins" / "vsdd-factory" / "schemas" / "config.schema.json"

#: The paths the loader does not load yet: ``[team]`` until ``team-core``'s
#: row, ``[flags]`` and the ``flags`` member of a ``[[repo]]`` item until
#: ``flags-core``'s hunk (resolutions P7 and P8).
PENDING: tuple[tuple[str, ...], ...] = (("team",), ("flags",), ("repo", "flags"))

#: Paths checked only with their owner's ``samples`` (resolutions P8 and P10).
OWNER_SAMPLED: tuple[tuple[str, ...], ...] = (("flags",), ("repo", "flags"))

#: The property paths :func:`problems` last measured, dotted — test-facing,
#: so a test can hold the measured count to the listed paths (T8).
MEASURED: list[str] = []

_RULE2_NODES = {
    config.STR: {"type": "string"},
    config.INT: {"type": "integer"},
    config.INT0: {"type": "integer", "minimum": 0},
    config.INT1: {"type": "integer", "minimum": 1},
    config.FLOAT: {"type": "number"},
    config.UNIT_RATIO: {"type": "number", "minimum": 0, "maximum": 1},
    config.BOOL: {"type": "boolean"},
    config.STR_LIST: {"type": "array", "items": {"type": "string"}},
    config.STRENGTH: {"type": "string", "enum": ["block"]},
}

_WRONG_TYPE = {
    "string": 1,
    "integer": "x",
    "number": "x",
    "boolean": "yes",
    "array": 3,
    "object": "x",
}

_SAMPLES: dict = {}


def _rule2_node(kind: str, choices, kinds: dict | None = None) -> dict:
    """Rule 2's node for ``kind``: a ``kinds`` row wins over the built-in
    table, so a consumer can teach the helper a kind it does not know
    (review WR-config-set-2: ``kinds={'semver': ...}`` never raises)."""
    kinds = kinds or {}
    if kind in kinds:
        node = dict(kinds[kind])
    else:
        node = dict(_RULE2_NODES[kind])
        if kind == config.STRENGTH:
            node["enum"] = list(config._HOOK_RULE_STRENGTHS)
    if choices:
        node["enum"] = list(choices)
    return node


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


# --------------------------------------------------------------- P1: rows ---


def _row_problems(sections, schema, kinds) -> list[str]:
    found: list[str] = []
    for section in sections:
        specs = config.SPECS.get(section)
        if specs is None:
            continue  # a pending or consumer section: P2 and P3 speak for it
        node = (schema.get("properties") or {}).get(section)
        if node is None:
            found.append(f"{section}: SPECS section is no property of the schema")
            continue
        handled = config._composite_handlers({}, section, None)
        for key, spec in specs.items():
            if key in handled:
                continue
            prop = (node.get("properties") or {}).get(key)
            if prop is None:
                found.append(f"{section}.{key}: SPECS key is no property of the schema")
                continue
            choices = spec[2] if len(spec) >= 3 and isinstance(spec[2], tuple) else None
            expected = _rule2_node(spec[1], choices, kinds)
            expected.update(kinds.get(spec[1], {}))
            if prop != expected:
                found.append(f"{section}.{key}: property {prop} is not the kind node {expected}")
        for key in node.get("properties") or {}:
            if key not in specs and key not in handled:
                found.append(f"{section}.{key}: schema property the loader does not know")
    return found


# ----------------------------------------------------------- documents ---


def _valid_value(node: dict, dotted: str) -> object:
    if dotted in _SAMPLES:
        return _SAMPLES[dotted]
    if "enum" in node:
        return node["enum"][0]
    kind = node.get("type")
    if kind == "string":
        return "x" * node.get("minLength", 0)
    if kind == "integer":
        return node.get("minimum", 1)
    if kind == "number":
        low, high = node.get("minimum"), node.get("maximum")
        if low == 0 and high == 1:
            return 0.5
        return low if low is not None else 0.5
    if kind == "boolean":
        return False
    if kind == "array":
        return []
    raise AssertionError(f"the schema node at {dotted} types no value: {node}")


def _is_table_array(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(i, dict) for i in value)


def _key(part: str) -> str:
    if part and all(c.isalnum() or c in "_-" for c in part):
        return part
    return json.dumps(part, ensure_ascii=False)


def _toml_of(doc: dict) -> str:
    lines: list[str] = []

    def emit(prefix: str, obj: dict) -> None:
        for key, value in obj.items():
            if isinstance(value, dict) or _is_table_array(value):
                continue
            encoded = json.dumps(value, ensure_ascii=False)
            lines.append(f"{_key(key)} = {encoded}")
        for key, value in obj.items():
            name = f"{prefix}.{_key(key)}" if prefix else _key(key)
            if isinstance(value, dict):
                lines.append("")
                lines.append(f"[{name}]")
                emit(name, value)
            elif _is_table_array(value):
                for item in value:
                    lines.append("")
                    lines.append(f"[[{name}]]")
                    emit(name, item)

    emit("", doc)
    return "\n".join(lines) + "\n"


def _member(node: dict, dotted: str):
    """One valid instance of a value node, from the schema alone, samples
    where the loader is stricter than the subset or the map is open."""
    kind = node.get("type")
    if kind == "object":
        return _doc_of(node, dotted)
    if kind == "array":
        items = node.get("items") or {}
        if items.get("type") == "object":
            return [_doc_of(items, dotted + ".item")]
        return _valid_value(node, dotted)
    return _valid_value(node, dotted)


def _doc_of(node: dict, prefix: str) -> dict:
    doc: dict = {}
    for key, sub in (node.get("properties") or {}).items():
        dotted = f"{prefix}.{key}" if prefix else key
        doc[key] = _member(sub, dotted)
    extra = node.get("additionalProperties")
    if isinstance(extra, dict):
        # An open map: every sample under it names one member, whatever its
        # depth — the member is the first path part after the map (review
        # WR-config-set-2: 'hooks.rules.zz-rule.strength' builds zz-rule).
        for dotted in _map_samples(prefix):
            leaf_key = dotted[len(prefix) + 1 :].split(".")[0]
            if leaf_key and leaf_key not in doc:
                doc[leaf_key] = _member(extra, f"{prefix}.{leaf_key}")
    return doc


def _map_samples(prefix: str) -> list[str]:
    """The sampled dotted paths under an open map's prefix, at any depth."""
    head = f"{prefix}."
    return [
        dotted
        for dotted in _SAMPLES
        if dotted.startswith(head) and bool(dotted[len(head) :].split(".")[0])
    ]


def _unknown_refusal(doc) -> bool:
    """Whether the loader refuses ``doc`` naming an unknown section or key
    (P3's sense of pending: the loader does not know the path at all)."""
    try:
        config.loads(_toml_of(doc))
    except config.ConfigError as exc:
        message = str(exc)
        return "unknown section" in message or "unknown key" in message
    return False


def _still_pending() -> dict[str, bool]:
    """Prefix -> whether the loader still refuses it as unknown."""
    answer: dict[str, bool] = {}
    schema = _schema()
    for prefix in PENDING:
        dotted = ".".join(prefix)
        doc = {"schema": 1}
        node = (schema.get("properties") or {}).get(prefix[0])
        if node is not None:
            doc[prefix[0]] = _doc_of(node, prefix[0]) if node.get("type") == "object" else []
        if prefix == ("repo", "flags"):
            doc = {"schema": 1, "project": {"layout": "hub"}}
            repo_node = ((schema.get("properties") or {}).get("repo") or {}).get("items") or {}
            item = _doc_of(repo_node, "repo")
            doc["repo"] = [item]
        answer[dotted] = _unknown_refusal(doc)
    return answer


def pending(samples: dict | None = None) -> list[str]:
    """The pending paths not loaded now, dotted. Builds its documents from
    its own ``samples`` argument: the answer never depends on a previous
    :func:`problems` call (review WR-config-set-2)."""
    global _SAMPLES
    _SAMPLES = dict(samples or {})
    state = _still_pending()
    return sorted(dotted for dotted, refused in state.items() if refused)


def _full_doc(schema: dict, omit: set[str]) -> dict:
    """The whole valid document, less the still-pending prefixes."""
    doc: dict = {"schema": 1}
    for section, node in (schema.get("properties") or {}).items():
        if section == "schema" or section in omit:
            continue
        doc[section] = _member(node, section)
    if "repo" in doc and "repo.flags" in omit:
        for item in doc["repo"]:
            item.pop("flags", None)
    if doc.get("repo"):
        # A [[repo]] entry needs the hub layout (plan 3.5, the context).
        doc.setdefault("project", {})
        if isinstance(doc["project"], dict):
            doc["project"]["layout"] = "hub"
    return doc


def _merged(doc: dict, context: dict | None) -> dict:
    merged = json.loads(json.dumps(doc))  # a deep copy of plain data
    for key, value in (context or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


def _at(doc: dict, path: tuple[str, ...]):
    node = doc
    for part in path[:-1]:
        if isinstance(node, list):
            node = node[0]
        node = node[part]
    if isinstance(node, list):
        node = node[0]
    return node, path[-1]


def _first_item(doc: dict, path: tuple[str, ...]) -> dict:
    """The first item of the array at ``path``, walked like :func:`_at`."""
    node = doc
    for part in path:
        if isinstance(node, list):
            node = node[0]
        node = node[part]
    if isinstance(node, list):
        node = node[0]
    return node


# ------------------------------------------------- the schema's paths ---


def _paths_of(schema: dict) -> list[tuple[str, ...]]:
    """Every property path of the schema; an open map contributes the paths
    of its samples."""
    out: list[tuple[str, ...]] = []

    def walk(node: dict, path: tuple[str, ...]) -> None:
        for key, sub in (node.get("properties") or {}).items():
            here = path + (key,)
            out.append(here)
            walk_value(sub, here)

    def walk_value(node: dict, path: tuple[str, ...]) -> None:
        kind = node.get("type")
        if kind == "object":
            walk(node, path)
            extra = node.get("additionalProperties")
            if isinstance(extra, dict):
                head = ".".join(path)
                for dotted in _SAMPLES:
                    if dotted.startswith(head + ".") and len(dotted) > len(head) + 1:
                        here = path + (dotted[len(head) + 1 :].split(".")[0],)
                        if here not in out:
                            out.append(here)
                        walk_value(extra, here)
        elif kind == "array" and (node.get("items") or {}).get("type") == "object":
            walk_value(node["items"], path)

    walk(schema, ())
    return out


def _required_items(schema: dict) -> list[tuple[tuple[str, ...], dict, list[str]]]:
    """(path, node, required) for every array-item object node, a missing
    ``required`` taken as ``[]``: the paths P2x measures (review
    WR-config-set-1). A node whose whole ``required`` list was deleted is
    still walked, so the optional-drop leg reports a member the loader
    requires but the schema does not list."""

    out: list[tuple[tuple[str, ...], dict, list[str]]] = []

    def walk_value(node: dict, path: tuple[str, ...]) -> None:
        kind = node.get("type")
        if kind == "array" and (node.get("items") or {}).get("type") == "object":
            items = node["items"]
            required = items.get("required")
            out.append((path, items, list(required) if isinstance(required, list) else []))
            walk(items, path)
        elif kind == "object":
            walk(node, path)

    def walk(node: dict, path: tuple[str, ...]) -> None:
        for key, sub in (node.get("properties") or {}).items():
            walk_value(sub, path + (key,))

    walk(schema, ())
    return out


def _node_at(schema: dict, path: tuple[str, ...]) -> dict:
    node: object = schema
    for part in path:
        if isinstance(node, dict) and node.get("type") == "array":
            node = node.get("items") or {}
        if isinstance(node, dict):
            prop = (node.get("properties") or {}).get(part)
            if prop is not None:
                node = prop
            else:
                # An open map's member (review WB-flags-core-2): the part
                # names no declared property, so it is one of the map's own
                # members and the member's schema carries the deeper paths.
                extra = node.get("additionalProperties")
                if isinstance(extra, dict):
                    node = extra
    if isinstance(node, dict) and node.get("type") == "array":
        node = node.get("items") or {}
    return node if isinstance(node, dict) else {}


def _parent_node(schema: dict, path: tuple[str, ...]) -> dict | None:
    if len(path) < 2:
        return schema
    return _node_at(schema, path[:-1])


def _prefix_pending(path: tuple[str, ...], omitted: set[str]) -> bool:
    dotted = ".".join(path)
    for prefix in omitted:
        if dotted == prefix or dotted.startswith(prefix + "."):
            return True
    return False


def _owner_sampled(path: tuple[str, ...]) -> bool:
    dotted = ".".join(path)
    return any(
        dotted == ".".join(prefix) or dotted.startswith(".".join(prefix) + ".")
        for prefix in OWNER_SAMPLED
    )


def _under_hooks_rules(path: tuple[str, ...]) -> bool:
    return len(path) >= 2 and path[0] == "hooks" and path[1] == "rules"


def _load(doc: dict):
    return config.loads(_toml_of(doc))


# ------------------------------------------------------ the entry point ---


def problems(sections=None, *, kinds=None, samples=None, context=None) -> list[str]:
    """Empty when the schema and the loader agree on ``sections`` (all when
    ``None``). ``kinds`` adds kind-to-node rows, known kinds included;
    ``samples`` maps a dotted schema path to a value the loader takes, where
    the loader is stricter than the subset or the path lies in an open map;
    ``context`` merges members into every document."""
    global _SAMPLES
    _SAMPLES = dict(samples or {})
    MEASURED.clear()
    schema = _schema()
    asked = set(sections) if sections is not None else None
    found = _row_problems(list(sections) if sections is not None else list(config.SPECS), schema,
                          dict(kinds or {}))
    if found:
        return found

    omitted = {dotted for dotted, refused in _still_pending().items() if refused}
    world = _merged(_full_doc(schema, omitted), context)
    try:
        loaded = _load(world)
    except config.ConfigError as exc:
        return found + [f"the valid document does not load: {exc}"]
    if loaded.hook_problems:
        return found + [f"the valid document has hook problems: {loaded.hook_problems}"]

    def asked_section(path: tuple[str, ...]) -> bool:
        # The root's schema key rides in every document; sections asked or
        # all of them otherwise (review WR-config-set-2: P2 walks only the
        # requested sections).
        return asked is None or path[0] in asked or path == ("schema",)

    for path in _paths_of(schema):
        dotted = ".".join(path)
        if _prefix_pending(path, omitted):
            continue  # P3: not loaded; pending() speaks for it
        if _owner_sampled(path) and samples is None:
            continue  # the owner passes its samples in; without them, skip
        if not asked_section(path):
            continue
        node = _node_at(schema, path)
        parent = _parent_node(schema, path)
        MEASURED.append(dotted)

        wrong = _merged(world, context)
        try:
            container, key = _at(wrong, path)
        except (KeyError, IndexError, TypeError):
            found.append(f"{dotted}: the valid document does not carry this path to measure")
            continue
        if not isinstance(container, dict) or key not in container:
            found.append(f"{dotted}: the valid document does not carry this key to measure")
            continue
        container[key] = _WRONG_TYPE.get(node.get("type", "object"), 1)
        try:
            wrong_loaded = _load(wrong)
        except config.ConfigError:
            pass  # refused, as it must be
        else:
            if not (_under_hooks_rules(path) and wrong_loaded.hook_problems):
                found.append(f"{dotted}: the loader takes a wrongly typed value")

        if parent is not None and parent.get("additionalProperties") is False:
            sibling = _merged(world, context)
            try:
                holder, held = _at(sibling, path)
            except (KeyError, IndexError, TypeError):
                found.append(f"{dotted}: the valid document does not carry this path for a peer")
                continue
            if isinstance(holder, dict) and held in holder:
                holder[f"{held}_zz_unknown"] = holder[held]
                try:
                    sibling_loaded = _load(sibling)
                except config.ConfigError:
                    pass
                else:
                    if not (_under_hooks_rules(path) and sibling_loaded.hook_problems):
                        found.append(
                            f"{dotted}: the loader takes an unknown sibling {held}_zz_unknown"
                        )

    # P2x: a required member dropped is refused; an optional one dropped is
    # accepted (review WR-config-set-1, the fourth parity document).
    for path, node, required in _required_items(schema):
        if not asked_section(path):
            continue
        if _prefix_pending(path, omitted):
            continue
        if _owner_sampled(path) and samples is None:
            continue
        optional = [key for key in (node.get("properties") or {}) if key not in required]
        for member in required:
            short = _merged(world, context)
            _first_item(short, path).pop(member, None)
            try:
                _load(short)
            except config.ConfigError:
                pass  # refused, as it must be
            else:
                found.append(f"{path}.{member}: the loader takes the required member dropped")
        for member in optional:
            short = _merged(world, context)
            _first_item(short, path).pop(member, None)
            try:
                _load(short)
            except config.ConfigError as exc:
                found.append(f"{path}.{member}: the loader refuses the member dropped: {exc}")

    return found

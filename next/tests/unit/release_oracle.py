"""The second writer of the version files (plan widen/wave-4/release.md
5.4 (1), ``rf::differential``): an independent reading of the sentences,
against ``release_files.write_version`` over 300 seeded documents a form.

The oracle walks the parsed document and splices the new value at the first
quoted occurrence whose splice parses to the old document with the one key
set, travelling the candidates from the end; a seeded document holds at most
one candidate that parses equal, so the direction agrees with the first
working occurrence the product takes.
"""

from __future__ import annotations

import json
import tomllib

_FAIL = object()


def set_key(text: str, entry: dict, version: str):
    """The oracle's answer: the new text, or :data:`_FAIL` when the
    sentences refuse. Same signature as ``write_version``."""
    path = str(entry.get("path", "") or "")
    suffix = "." + path.rsplit(".", 1)[-1] if "." in path else ""
    if suffix not in (".toml", ".json"):
        return _FAIL
    loader = tomllib.loads if suffix == ".toml" else json.loads
    key = str(entry.get("key", "") or "")
    if not key:
        return version + "\n"
    try:
        old_document = loader(text)
    except ValueError:
        return _FAIL
    expected = _with(old_document, key.split("."), version)
    if expected is None:
        return _FAIL
    old_value = _at(old_document, key.split("."))
    if not isinstance(old_value, str):
        return _FAIL
    for index in _candidates(text, old_value):
        spliced = text[:index] + version + text[index + len(old_value):]
        try:
            if loader(spliced) == expected:
                return spliced
        except ValueError:
            continue
    return _FAIL


def _candidates(text: str, old: str):
    """The quoted occurrences, travelled from the end."""
    found = []
    start = 0
    while True:
        index = text.find(old, start)
        if index < 0:
            break
        if text[index - 1:index] in "\"'" and text[index + len(old):
                                                  index + len(old) + 1] in "\"'":
            found.append(index)
        start = index + len(old)
    return reversed(found)


def _at(document, parts):
    node = document
    for part in parts:
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _with(document, parts, value):
    if not isinstance(document, dict):
        return None
    out = dict(document)
    node = out
    for part in parts[:-1]:
        inner = node.get(part)
        if not isinstance(inner, dict):
            return None
        copy = dict(inner)
        node[part] = copy
        node = copy
    node[parts[-1]] = value
    return out


def seeded_documents(form: str, count: int = 300):
    """Deterministic documents of one form, each with a version to replace,
    decoy equal values, and noise the splices must survive."""
    documents = []
    for seed in range(count):
        version = f"1.{seed % 10}.{seed % 7}"
        decoy = f"9.{seed % 5}.{seed % 3}"
        if form == "toml":
            documents.append(_toml_doc(seed, version, decoy))
        else:
            documents.append(_json_doc(seed, version, decoy))
    return documents


def _toml_doc(seed: int, version: str, decoy: str) -> str:
    if seed % 5 == 0:
        # the version's value quoted before the key: an unchecked first
        # replacement would rewrite the wrong line
        return (f'prev = "{version}"\nversion = "{version}"\n'
                f'alias = "{decoy}"\n')
    if seed % 7 == 0:
        # literal (single-quoted) strings: the splice must quote the same way
        return (f"# seed {seed}\nname = 'seed{seed}'\nversion = '{version}'\n"
                f"alias = '{decoy}'\n")
    if seed % 3 == 0:
        # the version's value twice: only the key the entry names may move
        return (
            f'# seed {seed}\nname = "seed{seed}"\nversion = "{version}"\n'
            f'[package]\nrevision = "0.{seed}"\nnote = "{version}"\n'
            f'y = {{ version = "{decoy}" }}\n'
        )
    return (
        f'# seed {seed}\nname = "seed{seed}"\nversion = "{version}"\n'
        f'alias = "{decoy}"\ntags = ["{decoy}", "x{seed}"]\n'
    )


def _json_doc(seed: int, version: str, decoy: str) -> str:
    if seed % 5 == 0:
        document = {"prev": version, "version": version, "meta": {"note": decoy},
                    "tags": [decoy, f"x{seed}"]}
        return json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    if seed % 7 == 0:
        # compact separators: a splice must survive a document without spaces
        document = {"name": f"seed{seed}", "version": version,
                    "meta": {"note": decoy}, "tags": [decoy]}
        return json.dumps(document, ensure_ascii=False,
                          separators=(",", ":")) + "\n"
    document = {
        "name": f"seed{seed}",
        "version": version,
        "meta": {"note": decoy, "depth": seed % 4},
        "tags": [decoy, f"x{seed}"],
    }
    if seed % 2 == 0:
        document["sub"] = {"version": decoy}
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"

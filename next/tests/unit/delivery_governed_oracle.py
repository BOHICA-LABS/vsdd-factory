"""The second reader of the manifest grammars (plan
widen/wave-3/delivery-governed.md 5.4, ``gd::differential``).

Written from the sentences of the spec's "What the tool measures" alone, as
the oracle of :func:`vsdd.delivery.dependencies.read` and
:func:`vsdd.delivery.dependencies.approved`: 400 generated documents a
seeded form produces — forms outside the grammar among them, which both
sides refuse — each read by both sides and compared: the entries and the
rest, and, when the two readings disagree, the winner by the sentence. The
approved list is compared over generated ``dependencies.toml`` documents
against a root the test wrote them at.
"""

from __future__ import annotations

import json
import random
import re

_NAMES = ["requests", "pyyaml", "flask", "click", "attrs", "django", "numpy"]
_NPM_NAMES = ["react", "left-pad", "@scope/pkg", "chalk"]
_SPECS = [">=2.31", "==1.0.0", "^18.2", "~3.1", "2.0", ">=1,<2"]


def _pypi_norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def generate(seed: int) -> tuple:
    """One generated document: ``(basename, text)``. Every seventh document
    of a form stands outside the grammar, and both readers refuse it."""
    rng = random.Random(seed)
    form = seed % 5
    broken = seed % 7 == 0
    if form == 0:
        deps = {rng.choice(_NPM_NAMES): rng.choice(_SPECS) for _ in range(rng.randint(0, 4))}
        document = {"name": "generated", "dependencies": deps,
                    "scripts": {"build": "tsc"}}
        if seed % 10 == 0:
            document["peerDependencies"] = {"peer-one": "1.0"}
        if broken:
            document["dependencies"] = {"lost": None}  # a null value
        return "package.json", json.dumps(document)
    if form == 1:
        # the spec is the rest of the line, white space removed: spaced
        # forms and a comma list carry one spec as their tight spelling
        # (WR-delivery-governed-10)
        lines = []
        for name in rng.sample(_NAMES, 3):
            bound = rng.randint(1, 9)
            lines.append(rng.choice([
                f"{name}>={bound}",
                f"{name} >= {bound}",
                f"{name} >= {bound} , <{bound + 2}",
                f"{name}>={bound},{bound + 2} < 99",
            ]))
        if seed % 10 == 0:
            lines.append("# a comment")
            lines.append("")
        if broken:
            lines.append("./vendor/generated-1.0-py3-none-any.whl")
        return "requirements.txt", "\n".join(lines) + "\n"
    if form == 2:
        text = (
            '[package]\nname = "gen"\nversion = "0.1.0"\n\n[dependencies]\n'
            'serde = { version = "1.0" }\nlazy_static = "1.4"\n'
            f'whatever = {{ version = "{rng.choice(_SPECS[:3])}" }}\n'
        )
        if broken:
            text += 'dependencies = "a string, no table"\n'
        return "Cargo.toml", text
    if form == 3:
        text = (
            "module example.com/gen\n\ngo 1.21\n\nrequire (\n"
            "    github.com/rs/xid v1.5.0\n"
            "    golang.org/x/text v0.14.0 // indirect\n)\n"
        )
        if broken:
            text += "require a-line-without-version\n"
        return "go.mod", text
    spaced = []
    for name in rng.sample(_NAMES, 3):
        pad1 = " " * rng.choice((0, 1))
        pad2 = " " * rng.choice((0, 1))
        spaced.append('    "%s%s>=%s%d"' % (name, pad1, pad2, rng.randint(1, 5)))
    rows = ",\n".join(spaced)
    text = (
        '[project]\nname = "gen"\nversion = "1.0"\ndependencies = [\n'
        f"{rows},\n]\n\n"
        '[project.optional-dependencies]\ndev = ["pytest>=7"]\n\n'
        '[build-system]\nrequires = ["setuptools>=60"]\n'
        'build-backend = "setuptools.build_meta"\n\n'
        '[tool.ruff]\nline-length = 100\n'
    )
    if broken:
        text = '[project]\nname = "gen"\ndependencies = "not a list"\n'
    return "pyproject.toml", text


class Oracle:
    """The second reading: what 5.4 (1) says, plainly."""

    def __init__(self):
        self.mismatch = ""

    def read(self, basename: str, text: str):
        import vsdd.delivery.dependencies as dep

        made = dep.read(basename, text)
        want = self._read(basename, text)
        if made is None or want is None:
            if made is not want:
                self.mismatch = f"{basename}: one side refuses ({made is None}/{want is None})"
                return False
            return True
        if [tuple(one) for one in made.entries] != [tuple(one) for one in want.entries]:
            self.mismatch = (
                f"{basename}: entries differ\n  built: {made.entries}\n  oracle: {want.entries}"
            )
            return False
        if made.rest != want.rest:
            self.mismatch = (
                f"{basename}: rest differs\n  built: {made.rest!r}\n  oracle: {want.rest!r}"
            )
            return False
        return True

    def approved(self, root) -> bool:
        """The approved list over the ``dependencies.toml`` the test wrote at
        ``root``, by the sentence of 5.4 (2): only ``[[dependency]]`` tables
        of the three string cells, ``*`` any; anything else approves
        nothing."""
        import tomllib
        import vsdd.delivery.dependencies as dep

        from vsdd.policy import load
        from pathlib import Path

        path = Path(root) / load("artifacts")["dependencies"]["glob"]
        want_entries, want_any = [], set()
        note = ""
        if not path.is_file():
            note = "absent"
        else:
            try:
                document = tomllib.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError):
                note = "unread"
                document = None
            if document is not None:
                rows = document.get("dependency")
                if rows is None:
                    note = "no row"
                elif set(document) - {"dependency"} or not isinstance(rows, list):
                    note = "grammar"
                else:
                    for row in rows:
                        made = self._row(row)
                        if made is None:
                            note = "grammar"
                            want_entries, want_any = [], set()
                            break
                        want_entries.append(made)
                        if made[2] == "*":
                            want_any.add((made[0], made[1]))
        made = dep.approved(root)
        if note:
            if made.entries or not made.note:
                self.mismatch = f"approved: built {[tuple(o) for o in made.entries]} " \
                                f"where the oracle refuses ({note})"
                return False
            return True
        if [tuple(one) for one in made.entries] != [tuple(o) for o in want_entries]:
            self.mismatch = (
                "approved: entries differ\n"
                f"  built: {made.entries}\n  oracle: {want_entries}"
            )
            return False
        for ecosystem, name in want_any:
            if (ecosystem, name) not in made.any_version:
                self.mismatch = f"approved: {(ecosystem, name)} is not any_version"
                return False
        for one in made.any_version:
            if one not in want_any:
                self.mismatch = f"approved: {one} is any_version where the oracle holds none"
                return False
        return True

    @staticmethod
    def _row(row):
        if not isinstance(row, dict) or set(row) != {"ecosystem", "name", "version"}:
            return None
        ecosystem, name, version = row["ecosystem"], row["name"], row["version"]
        if ecosystem not in ("npm", "pypi", "cargo", "go"):
            return None
        if not isinstance(name, str) or not name or not isinstance(version, str) or not version:
            return None
        if ecosystem == "pypi":
            found = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*(.*)$", f"{name} {version}")
            if not found:
                return None
            name, version = _pypi_norm(found.group(1)), "".join(found.group(2).split())
        return (ecosystem, name, version)

    def _read(self, basename: str, text: str):
        if basename == "package.json":
            try:
                document = json.loads(text)
            except ValueError:
                return None
            if not isinstance(document, dict):
                return None
            entries = []
            for key in ("dependencies", "devDependencies", "peerDependencies",
                        "optionalDependencies"):
                if key not in document:
                    continue
                table = document[key]
                if not isinstance(table, dict):
                    return None
                for name, value in table.items():
                    made = self._spec_of(value)
                    if made is None:
                        return None
                    entries.append(("npm", name, made))
            rest = {key: value for key, value in document.items()
                    if key not in ("dependencies", "devDependencies", "peerDependencies",
                                   "optionalDependencies", "name", "version", "description",
                                   "license", "author", "files", "main", "module", "types",
                                   "exports", "bin", "repository", "scripts", "engines",
                                   "private", "type")}
            kept = {key: value for key, value in rest.items() if value}
            return self._wrap(entries, json.dumps(kept, sort_keys=True, separators=(",", ":"))
                              if kept else "")
        if basename == "requirements.txt":
            entries = []
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                cut = stripped.find(" #")
                if cut >= 0:
                    stripped = stripped[:cut].rstrip()
                if not stripped:
                    continue
                if stripped.startswith("-") or "://" in stripped or stripped.endswith("\\"):
                    return None
                found = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)(.*)$", stripped)
                if not found:
                    return None
                entries.append(("pypi", _pypi_norm(found.group(1)),
                                "".join(found.group(2).split())))
            return self._wrap(entries, "")
        if basename == "Cargo.toml":
            import tomllib

            try:
                document = tomllib.loads(text)
            except (ValueError, UnicodeDecodeError):
                return None
            if not isinstance(document, dict):
                return None
            entries = []
            sections = ("dependencies", "dev-dependencies", "build-dependencies")
            for section in sections:
                if section in document:
                    made = self._pairs("cargo", document[section])
                    if made is None:
                        return None
                    entries.extend(made)
            workspace = document.get("workspace") or {}
            if not isinstance(workspace, dict):
                return None
            if "dependencies" in workspace:
                made = self._pairs("cargo", workspace["dependencies"])
                if made is None:
                    return None
                entries.extend(made)
            targets = document.get("target") or {}
            if not isinstance(targets, dict):
                return None
            for one in targets.values():
                if isinstance(one, dict):
                    for section in sections:
                        if section in one:
                            made = self._pairs("cargo", one[section])
                            if made is None:
                                return None
                            entries.extend(made)
            rest = {key: value for key, value in document.items()
                    if key not in (*sections, "target", "package", "lib", "bin", "test",
                                   "bench", "features", "profile", "lints")}
            if "workspace" in document:
                rest["workspace"] = {
                    key: value for key, value in workspace.items()
                    if key not in ("dependencies", "members", "exclude", "resolver")
                }
            kept = {key: value for key, value in rest.items() if value}
            return self._wrap(entries, json.dumps(kept, sort_keys=True, separators=(",", ":"))
                              if kept else "")
        if basename == "go.mod":
            entries = []
            other = []
            inside = False
            for line in text.splitlines():
                body = line.strip()
                cut = body.find("//")
                if cut >= 0:
                    body = body[:cut].strip()
                if not body:
                    continue
                if re.match(r"require\s+\(", body):
                    inside = True
                    continue
                if body == ")":
                    inside = False
                    continue
                if inside:
                    found = re.match(r"(\S+)\s+(\S+)\s*$", body)
                    if not found:
                        return None
                    entries.append(("go", found.group(1), found.group(2)))
                    continue
                found = None
                if re.match(r"require\s+\S", body):
                    found = re.match(r"(\S+)\s+(\S+)\s*$", body[len("require"):].strip())
                    if not found:
                        return None
                if found:
                    entries.append(("go", found.group(1), found.group(2)))
                    continue
                if body.split(None, 1)[0] in ("module", "go", "toolchain"):
                    continue
                other.append(line)
            return self._wrap(entries, "\n".join(other))
        if basename == "pyproject.toml":
            import tomllib

            try:
                document = tomllib.loads(text)
            except (ValueError, UnicodeDecodeError):
                return None
            if not isinstance(document, dict):
                return None
            entries = []
            project = document.get("project") or {}
            if not isinstance(project, dict):
                return None
            values = project.get("dependencies")
            if values is not None:
                made = self._py_list(values)
                if made is None:
                    return None
                entries.extend(made)
            for table in (project.get("optional-dependencies"),
                          document.get("dependency-groups")):
                if table is None:
                    continue
                if not isinstance(table, dict):
                    return None
                for group in table.values():
                    made = self._py_list(group)
                    if made is None:
                        return None
                    entries.extend(made)
            build_system = document.get("build-system") or {}
            if not isinstance(build_system, dict):
                return None
            requires = build_system.get("requires")
            if requires is not None:
                made = self._py_list(requires)
                if made is None:
                    return None
                entries.extend(made)
            project_rest = {
                key: value for key, value in project.items()
                if key not in ("dependencies", "optional-dependencies", "name", "version",
                               "description", "readme", "requires-python", "license",
                               "authors", "urls", "scripts")
            }
            tool = document.get("tool") or {}
            rest = {
                "project": project_rest,
                "dependency-groups": {},
                "build-system": {},
                "tool": {key: value for key, value in tool.items()
                         if key not in ("ruff", "pytest", "mypy", "coverage")},
            }
            kept = {key: value for key, value in rest.items() if value}
            return self._wrap(entries, json.dumps(kept, sort_keys=True, separators=(",", ":"))
                              if kept else "")
        return None

    @staticmethod
    def _pairs(ecosystem: str, table):
        if not isinstance(table, dict):
            return None
        entries = []
        for name, value in table.items():
            spec = Oracle._spec_of(value)
            if spec is None:
                return None
            entries.append((ecosystem, name, spec))
        return entries

    @staticmethod
    def _spec_of(value):
        if isinstance(value, str):
            return value
        if isinstance(value, (bool, int, float, list, dict)):
            return json.dumps(value, sort_keys=True, separators=(",", ":"))
        return None

    @staticmethod
    def _py_list(values):
        if not isinstance(values, list):
            return None
        entries = []
        for raw in values:
            if not isinstance(raw, str):
                return None
            found = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)(.*)$", raw.strip())
            if not found:
                return None
            entries.append(("pypi", _pypi_norm(found.group(1)),
                            "".join(found.group(2).split())))
        return entries

    @staticmethod
    def _wrap(entries, rest: str):
        import vsdd.delivery.dependencies as dep

        return dep.Manifest(tuple(dep.Entry(*one) for one in entries), rest)


_ECOGRAMS = ["pypi", "npm", "cargo", "go", "lua", ""]
_VERSIONS = [">=2.31", "*", "==1.0.0", ">= 2 , < 3", "1.0", ""]


def generated_rows(seed: int) -> tuple:
    """The rows of one generated ``dependencies.toml`` (5.4 (2),
    WR-delivery-governed-9): rows inside the grammar — a spaced pypi spec
    among them (WR-delivery-governed-10) — and rows outside it, which lose
    the file's approval wholly: a row missing a cell or carrying an extra
    one, a bad ecosystem, a version no string, an empty cell. Answers
    ``(rows, other)``; some seeds ride with a top-level table of another
    name besides the rows — the document 5.4 (2) refuses outright, nothing
    at the top level but the ``[[dependency]]`` rows
    (WR-delivery-governed-C2-2)."""
    rng = random.Random(seed ^ 0x5A5A)
    rows = []
    for _ in range(rng.randint(0, 5)):
        row = {
            "ecosystem": rng.choice(_ECOGRAMS),
            "name": rng.choice(_NAMES + _NPM_NAMES + ["@scope/lib", "a-b_c"]),
            "version": rng.choice(_VERSIONS),
        }
        roll = rng.random()
        if roll < 0.15:
            row.pop(rng.choice(["ecosystem", "name", "version"]), None)
        elif roll < 0.25:
            row["extra"] = "x"
        elif roll < 0.30:
            row["version"] = rng.choice([1, ["1", "2"]])  # no string: outside
        rows.append(row)
    other = "other" if rng.random() < 0.15 else ""
    return rows, other


def rows_toml(rows: list, other: str = "") -> str:
    """The document the generated rows are written as: one
    ``[[dependency]]`` block a row, and — when ``other`` names one — a
    top-level table of that other name after them
    (WR-delivery-governed-C2-2), which the grammar of 5.4 (2) refuses
    outright."""
    blocks = []
    for row in rows:
        lines = ["[[dependency]]"]
        for key in ("ecosystem", "name", "version"):
            value = row.get(key)
            if isinstance(value, str):
                lines.append(f'{key} = "{value}"')
            elif value is not None:
                lines.append(f"{key} = {json.dumps(value)}")
        for key, value in row.items():
            if key not in ("ecosystem", "name", "version"):
                lines.append(f'{key} = "{value}"')
        blocks.append("\n".join(lines))
    text = "\n\n".join(blocks) + ("\n" if blocks else "")
    if other:
        text += f"\n[{other}]\nk = 1\n"
    return text

#!/bin/sh
# The terminal shim of vsdd-factory (packaging/terminal-shim.md, plan
# doctor.md 3.5, D11): finds the plugin copy this project uses and runs its
# bin/vsdd, so a person's terminal runs the version the project pins. Written
# by `vsdd doctor --install-shim`, whose tests hash these bytes and run them
# under sh, bash and dash.

msg_uv_missing="uv is not installed, so the vsdd tool cannot run. In your own terminal run: brew install uv (or: curl -LsSf https://astral.sh/uv/install.sh | sh), then restart Claude Code."

uv=$(command -v uv 2>/dev/null)
if [ -z "$uv" ]; then
  for d in "$HOME/.local/bin" "$HOME/.cargo/bin" /opt/homebrew/bin /usr/local/bin; do
    if [ -x "$d/uv" ]; then uv="$d/uv"; break; fi
  done
fi
if [ -z "$uv" ]; then
  printf 'vsdd-factory: %s\n' "$msg_uv_missing" >&2
  exit 2
fi

# The directory the resolver matches: the -C argument when the call carries
# one, else where the person stands (3.5).
dir="$PWD"
if [ "$1" = "-C" ]; then
  if [ -z "$2" ]; then
    printf 'vsdd: -C needs a directory argument\n' >&2
    exit 2
  fi
  dir="$2"
fi

install_path=$("$uv" run --quiet --no-config --offline --no-python-downloads --python '>=3.11' --no-project python - "$dir" <<'VSDD_RESOLVE'
import json
import os
import sys


def refuse(file, why):
    where = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    sys.stderr.write(
        "vsdd: vsdd-factory is not installed for %s (%s: %s); install it with /plugin\n"
        % (where, file, why))
    raise SystemExit(2)


def pluseum(entry):
    return (str(entry.get("installPath", "")), entry)


directory = os.path.realpath(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(
    os.environ.get("HOME", ""), ".claude")
file = os.path.join(base, "plugins", "installed_plugins.json")
try:
    with open(file, encoding="utf-8") as handle:
        data = json.load(handle)
except OSError:
    refuse(file, "the file is not readable")
except ValueError:
    refuse(file, "the file is not JSON")
plugins = data.get("plugins") if isinstance(data, dict) else None
if not isinstance(plugins, dict):
    refuse(file, "the file is not the grammar's")
claimed = []
user_entries = []
for key, entries in plugins.items():
    if not key.startswith("vsdd-factory@"):
        # the grammar is vsdd-factory@<marketplace>; a bare 'vsdd-factory'
        # key is another shape and is left to the refusal (WR-doctor-14)
        continue
    if not isinstance(entries, list):
        refuse(file, "the vsdd-factory entry is not a list")
    for row in entries:
        if not isinstance(row, dict):
            refuse(file, "an entry is not an object")
        where = row.get("projectPath")
        if where is None:
            if str(row.get("scope", "")) == "user":
                user_entries.append((key, row))
            continue
        resolved = os.path.realpath(str(where))
        if directory == resolved or directory.startswith(resolved + os.sep):
            claimed.append((len(resolved), key, row))
if claimed:
    claimed.sort(key=lambda one: one[0], reverse=True)
    _length, winner_key, winner = claimed[0]
    rivals = [one for one in claimed if one[0] == _length and one is not claimed[0]]
    for _length, rival_key, rival in rivals:
        if str(rival.get("installPath", "")) != str(winner.get("installPath", "")):
            refuse(file, "two entries claim the project")
elif user_entries:
    if len(user_entries) > 1:
        paths = {str(one.get("installPath", "")) for _key, one in user_entries}
        if len(paths) > 1:
            refuse(file, "two user entries claim the tool")
    winner_key, winner = user_entries[0]
else:
    refuse(file, "no vsdd-factory entry names the project or the user scope")
install = str(winner.get("installPath", ""))
if not install:
    refuse(file, "the winning entry names no install path")
if not os.path.isfile(os.path.join(install, "bin", "vsdd")):
    sys.stderr.write(
        "vsdd: this project's plugin copy (%s %s) has no bin/vsdd; "
        "run: claude plugin update %s --scope %s\n"
        % (winner_key, winner.get("version", ""), winner_key,
           winner.get("scope", "user")))
    raise SystemExit(2)
print(install)
VSDD_RESOLVE
) || exit 2

# A fault of the resolver leaves nothing to run.
if [ -z "$install_path" ]; then
  exit 2
fi

exec sh "$install_path/bin/vsdd" "$@"

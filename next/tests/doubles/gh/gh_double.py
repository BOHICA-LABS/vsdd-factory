"""The gh test double (plan delivery-pr.md 3.6, D2).

Started by the ``gh`` wrapper beside it. ``GH_DOUBLE_STATE`` names a state
directory that holds ``state.json`` (written under a file lock), ``log.jsonl``
and, inside the state, the path of the bare repository the double really
merges in. ``HANDLERS`` has one row for each form of D2; a call with no row
exits 1 with ``unsupported in the test double`` and is logged. A one-word
key answers every path of that verb: ``api`` carries its path as its next
word, so its single row is looked up by the first word alone.

The double answers the JSON of ``vsdd.delivery.host``'s tables: pull states
``OPEN``/``CLOSED``/``MERGED``, ``mergeable`` ``MERGEABLE``/``CONFLICTING``/
``UNKNOWN`` and, for checks, ``bucket`` ``pass``/``fail``/``pending``/
``skipping``/``cancel``. ``pr merge`` merges for real in the bare repository
and refuses a head other than ``--match-head-commit``; ``mergeable`` is a
trial merge, read through ``_trial_tree`` — the commands git 2.34 has, since
``git merge-tree --write-tree`` came with git 2.38 and the leg
linux-git-floor runs the floor (ORCH-210). The trial merge knows no rename
detection: a rename on one side with an edit of the old path on the other
reads ``CONFLICTING`` where git 2.38's ``--write-tree`` reads ``MERGEABLE``
(it would be paired by ``git diff --name-status -M`` if team-delivery came
to need renames).
"""

from __future__ import annotations

import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

#: The forms of D2, each keyed by its first two words.
HANDLERS: dict = {}

PULL_FILE = "number,url,state,headRefOid,headRefName,baseRefName,mergeable,mergeCommit,body,title"
CHECK_FILE = "bucket,name,link"


def _die(text: str, code: int = 1) -> None:
    sys.stderr.write(text.rstrip() + "\n")
    raise SystemExit(code)


def _state_dir() -> Path:
    raw = os.environ.get("GH_DOUBLE_STATE", "")
    if not raw:
        _die("GH_DOUBLE_STATE is not set: the test double has no state")
    path = Path(raw)
    if not path.is_dir():
        _die(f"GH_DOUBLE_STATE {raw} does not exist")
    return path


def _git_env(index: "Path | None" = None) -> dict:
    """The environment of a git call of the double: the identity, and
    ``GIT_INDEX_FILE`` where the call is one of the trial merge's."""
    env = dict(os.environ)
    # The bare repository holds no identity of its own; a commit made by the
    # double must never fail for wanting one.
    env.setdefault("GIT_AUTHOR_NAME", "Factory Double")
    env.setdefault("GIT_AUTHOR_EMAIL", "double@factory.test")
    env.setdefault("GIT_COMMITTER_NAME", "Factory Double")
    env.setdefault("GIT_COMMITTER_EMAIL", "double@factory.test")
    if index is not None:
        env["GIT_INDEX_FILE"] = str(index)
    return env


def _git(bare: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    done = subprocess.run(
        ["git", *args], cwd=bare, capture_output=True, text=True, env=_git_env()
    )
    if check and done.returncode != 0:
        _die(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done


# ------------------------------------------------------------------ state ---


class _Locked:
    """The state lock of one double directory."""

    def __init__(self, directory: Path):
        self._path = directory / "state.lock"

    def __enter__(self):
        self._handle = open(self._path, "a+b")  # noqa: SIM115 - closed on exit
        fcntl.flock(self._handle.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(self, *_):
        fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
        self._handle.close()


def _state_path(directory: Path) -> Path:
    return directory / "state.json"


def read_state(directory: Path) -> dict:
    """The state, read under the state lock: a reader never sees a half
    write (3.6)."""
    try:
        with _Locked(directory):
            return json.loads(_state_path(directory).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(directory: Path, state: dict) -> None:
    with _Locked(directory):
        _state_path(directory).write_text(
            json.dumps(state, sort_keys=True, indent=1), encoding="utf-8"
        )


def update_state(directory: Path, mutate) -> dict:
    with _Locked(directory):
        try:
            state = json.loads(_state_path(directory).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            state = {}
        state = mutate(state) or state
        _state_path(directory).write_text(
            json.dumps(state, sort_keys=True, indent=1), encoding="utf-8"
        )
    return state


def _log(directory: Path, argv: list[str]) -> None:
    line = json.dumps({"argv": argv, "cwd": os.getcwd()}, sort_keys=True)
    with _Locked(directory):
        with open(directory / "log.jsonl", "ab") as handle:
            handle.write((line + "\n").encode("utf-8"))


# ------------------------------------------------------------------ pulls ---


def _pull_of(state: dict, number: int) -> dict | None:
    for one in state.get("pulls", []):
        try:
            if int(one.get("number", 0)) == number:
                return one
        except (TypeError, ValueError):
            continue
    # a pull whose number is not an integer is answered as it sits, so the
    # caller sees the value and calls it unreadable
    for one in state.get("pulls", []):
        if not isinstance(one.get("number"), int):
            return one
    return None


def _url(state: dict, number: int) -> str:
    name = str(state.get("name", "acme/tally"))
    return f"https://github.com/{name}/pull/{number}"


def _trial_tree(bare: Path, base_head: str, head: str) -> "tuple[str, str]":
    """The trial merge behind ``mergeable`` and ``pr merge``: the verdict
    (``MERGEABLE``, ``CONFLICTING``, ``UNKNOWN``) and the merged tree.

    Commands git 2.34 has, never ``git merge-tree --write-tree`` (git
    2.38): a three-way ``read-tree`` into a temporary index under a
    scratch folder of the double's own, every path the read left unmerged
    content-merged by ``git merge-file``, the tree by ``git write-tree``.
    No work tree of the bare repository is used and no file is left
    there. Named limit (C1-5): no rename detection — a rename on one side
    with an edit of the old path on the other reads ``CONFLICTING`` where
    git 2.38's ``--write-tree`` reads ``MERGEABLE`` (a rename read that
    way would pair the paths by ``git diff --name-status -M``); symlink
    and submodule entries go through the same text content merge."""
    state = os.environ.get("GH_DOUBLE_STATE", "")
    scratch = tempfile.mkdtemp(
        prefix="gh-double-",
        dir=state if state and Path(state).is_dir() else None,
    )
    try:
        env = _git_env(Path(scratch) / "index")
        # read-tree's three-way form wants a work tree; the scratch folder
        # stands in for one, empty and owned by the double — the bare
        # repository itself gets no work tree
        env["GIT_WORK_TREE"] = str(scratch)
        base = subprocess.run(
            ["git", "merge-base", base_head, head],
            cwd=bare, capture_output=True, text=True, env=env,
        )
        if base.returncode != 0:
            return "UNKNOWN", ""
        merge_base = base.stdout.strip()
        done = subprocess.run(
            ["git", "read-tree", "-m", "--aggressive", merge_base, base_head, head],
            cwd=bare, capture_output=True, text=True, env=env,
        )
        if done.returncode != 0:
            return "UNKNOWN", ""
        if _resolve_unmerged(bare, env, Path(scratch)):
            return "CONFLICTING", ""
        written = subprocess.run(
            ["git", "write-tree"], cwd=bare, capture_output=True, text=True, env=env
        )
        if written.returncode != 0:
            return "UNKNOWN", ""
        return "MERGEABLE", written.stdout.strip()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _resolve_unmerged(bare: Path, env: dict, scratch: Path) -> bool:
    """Content-merge every path the three-way read left at stages; ``True``
    when any path stays conflicted — what ``merge-tree --write-tree``
    would answer exit 1 for."""
    unmerged = subprocess.run(
        ["git", "ls-files", "-u"], cwd=bare, capture_output=True, text=True, env=env
    )
    if unmerged.returncode != 0:
        return False
    stages: dict = {}
    for line in unmerged.stdout.splitlines():
        meta, path = line.split("\t", 1)
        mode, sha, stage = meta.split()
        stages.setdefault(path, {})[int(stage)] = (mode, sha)
    for path, got in stages.items():
        if 2 in got and 3 in got:
            blobs = {
                stage: subprocess.run(
                    ["git", "cat-file", "blob", sha],
                    cwd=bare, capture_output=True, env=env,
                ).stdout
                for stage, (_mode, sha) in got.items()
            }
            ours_path, base_path, theirs_path = (
                scratch / "ours", scratch / "base", scratch / "theirs"
            )
            base_data = blobs.get(1, b"")
            ours_path.write_bytes(blobs[2])
            base_path.write_bytes(base_data)
            theirs_path.write_bytes(blobs[3])
            merged = subprocess.run(
                ["git", "merge-file", "-L", "BASE", "-L", "BASE", "-L", "HEAD",
                 str(ours_path), str(base_path), str(theirs_path)],
                cwd=bare, capture_output=True, env=env,
            )
            # a positive exit is the number of conflicts left; a negative
            # one an error of the merge itself
            if merged.returncode > 0:
                return True
            if merged.returncode != 0:
                continue
            hashed = subprocess.run(
                ["git", "hash-object", "-w", str(ours_path)],
                cwd=bare, capture_output=True, text=True, env=env,
            )
            mode = got[2][0]
            subprocess.run(
                ["git", "update-index", "--cacheinfo",
                 f"{mode},{hashed.stdout.strip()},{path}"],
                cwd=bare, capture_output=True, text=True, env=env,
            )
        else:
            # one side deleted where the other changed: the conflict the
            # reference merge reads too
            return True
    return False


def _trial_mergeable(state: dict, head: str, base: str) -> str:
    """``mergeable`` as a trial merge of the two heads in the bare repository."""
    bare = Path(state.get("repo", ""))
    if not bare.is_dir():
        return "UNKNOWN"
    base_head = _git(bare, "rev-parse", f"refs/heads/{base}", check=False)
    if base_head.returncode != 0:
        return "UNKNOWN"
    verdict, _tree = _trial_tree(bare, base_head.stdout.strip(), head)
    return verdict


def _fresh_mergeable(state: dict, pull: dict) -> str:
    if pull.get("pinned_mergeable"):
        return str(pull["pinned_mergeable"])
    return _trial_mergeable(state, _live_head(state, pull), str(pull.get("base", "")))


def _form(pull: dict, fields: list[str], state: dict) -> dict:
    mergeable = _fresh_mergeable(state, pull)
    merged = pull.get("merged") or ""
    whole = {
        "number": pull.get("number"),
        "url": pull.get("url"),
        "state": pull.get("state", "OPEN"),
        "headRefOid": _live_head(state, pull),
        "headRefName": pull.get("branch", ""),
        "baseRefName": pull.get("base", ""),
        "mergeable": mergeable,
        # gh's export form for a commit (5.4 (3), P-GH): the double answers the
        # object, as the tool is seen to; a test forces the bare string by
        # writing it here directly
        "mergeCommit": {"oid": merged} if merged else None,
        "body": pull.get("body", ""),
        "title": pull.get("title", ""),
        "isCrossRepository": bool(pull.get("isCrossRepository", False)),
    }
    return {key: whole[key] for key in fields if key in whole}


def _live_head(state: dict, pull: dict) -> str:
    """The pull request's head as the branch now stands: a real host follows
    the branch, so a push of it moves the pull request's head."""
    bare = Path(str(state.get("repo", "")))
    branch = str(pull.get("branch", ""))
    if bare.is_dir() and branch:
        done = _git(bare, "rev-parse", f"refs/heads/{branch}", check=False)
        if done.returncode == 0:
            return done.stdout.strip()
    return str(pull.get("head", ""))


def _parse_fields(raw: str) -> list[str]:
    return [one.strip() for one in raw.split(",") if one.strip()]


# ---------------------------------------------------------------- handlers ---


def _h_list(directory: Path, args: dict, stdout) -> int:
    state = read_state(directory)
    fields = _parse_fields(args["json"])
    out = []
    for pull in sorted(state.get("pulls", []), key=lambda one: -int(one.get("number", 0))):
        if args.get("head") and pull.get("branch") != args["head"]:
            continue
        if args.get("base") and pull.get("base") != args["base"]:
            continue
        if args.get("state", "open") != "all" and pull.get("state", "").lower() != args["state"]:
            continue
        out.append(_form(pull, fields, state))
    json.dump(out, stdout, sort_keys=True)
    stdout.write("\n")
    return 0


def _h_view(directory: Path, args: dict, stdout) -> int:
    state = read_state(directory)
    pull = _pull_of(state, int(args["number"]))
    if pull is None:
        _die(f"could not resolve to pull request {args['number']}")
    fields = _parse_fields(args["json"])
    json.dump(_form(pull, fields, state), stdout, sort_keys=True)
    stdout.write("\n")
    return 0


def _h_create(directory: Path, args: dict, stdout) -> int:
    def mutate(current: dict) -> dict:
        number = int(current.get("next_number", 1))
        current["next_number"] = number + 1
        pull = {
            "number": number,
            "url": _url(current, number),
            "state": "OPEN",
            "head": args["head_oid"],
            "branch": args["head"],
            "base": args["base"],
            "merged": "",
            "body": args.get("body", ""),
            "title": args.get("title", ""),
        }
        pinned = current.pop("pin_next_mergeable", "")
        if pinned:
            # the double's own domain: MERGEABLE, CONFLICTING, UNKNOWN
            pull["pinned_mergeable"] = str(pinned).upper()
        current.setdefault("pulls", []).append(pull)
        return current

    current = update_state(directory, mutate)
    made = _pull_of(current, int(current["next_number"]) - 1)
    stdout.write(made["url"] + "\n")
    return 0


def _h_checks(directory: Path, args: dict, stdout) -> int:
    state = read_state(directory)
    table = state.get("checks", {}).get(str(args["number"]), [])
    json.dump(table, stdout, sort_keys=True)
    stdout.write("\n")
    return 0


def _h_merge(directory: Path, args: dict, stdout) -> int:
    state = read_state(directory)
    pull = _pull_of(state, int(args["number"]))
    if pull is None:
        _die(f"could not resolve to pull request {args['number']}")
    if pull.get("state") != "OPEN":
        _die(f"pull request {args['number']} is {pull.get('state')}, not open")
    wanted = args.get("match_head_commit", "")
    current_head = _live_head(state, pull)
    if wanted and wanted != current_head:
        _die(f"--match-head-commit {wanted} does not match the pull request's "
             f"head {current_head}")
    bare = Path(state.get("repo", ""))
    base = str(pull.get("base", ""))
    head = _live_head(state, pull)
    base_head = _git(bare, "rev-parse", f"refs/heads/{base}").stdout.strip()
    verdict, tree = _trial_tree(bare, base_head, head)
    if verdict != "MERGEABLE":
        _die(f"the pull request's head {head[:12]} does not merge cleanly "
             f"({verdict})")
    message_args = ["-m", args.get("subject", ""), "-m", args.get("body", "")]
    # --squash builds a one-parent commit of the pull request's change;
    # --merge builds a real merge commit with both heads as parents.
    parents = [base_head] if args.get("strategy") == "squash" else [base_head, head]
    commit_args = ["commit-tree", tree]
    for parent in parents:
        commit_args += ["-p", parent]
    commit_args += message_args
    made = _git(bare, *commit_args).stdout.strip()
    done = _git(bare, "update-ref", f"refs/heads/{base}", made, base_head, check=False)
    if done.returncode != 0:
        _die(f"the branch {base} moved: {done.stderr.strip()}")

    def mutate(current: dict) -> dict:
        one = _pull_of(current, int(args["number"]))
        one["state"] = "MERGED"
        one["merged"] = made
        return current

    update_state(directory, mutate)
    stdout.write(str(pull.get("url", "")) + "\n")
    return 0


def _h_close(directory: Path, args: dict, stdout) -> int:
    state = read_state(directory)
    pull = _pull_of(state, int(args["number"]))
    if pull is None:
        _die(f"could not resolve to pull request {args['number']}")

    def mutate(current: dict) -> dict:
        one = _pull_of(current, int(args["number"]))
        one["state"] = "CLOSED"
        return current

    update_state(directory, mutate)
    stdout.write(str(pull.get("url", "")) + "\n")
    return 0


def _h_sleep(directory: Path, args: dict, stdout) -> int:
    """The test seam of ``th::run_timeout``: hangs the given seconds."""
    import time

    time.sleep(float(args["words"][2] if len(args["words"]) > 2 else 30))
    return 0


def _h_api(directory: Path, args: dict, stdout) -> int:
    """``api -i <path>`` (plan doctor.md 3.4, WR-doctor-2): the status line
    and headers framed as the real tool frames them — every header ends
    ``\\r\\n`` and the header block closes with a ``\\r\\n`` blank line — and
    the exit the real tool gives: 0 under 400, 1 at 400 or above, 404 for a
    path with no entry."""
    state = read_state(directory)
    path = args["words"][1] if len(args["words"]) > 1 else ""
    entry = state.get("api", {}).get(path)
    if entry is None:
        stdout.write("HTTP/2.0 404 Not Found\r\n"
                     "X-GitHub-Api-Version: test\r\n\r\n"
                     + json.dumps({"message": "Not Found"}) + "\n")
        return 1
    status, body = entry
    code = int(status)
    stdout.write(f"HTTP/2.0 {code}\r\nX-GitHub-Api-Version: test\r\n\r\n{body}\n")
    return 1 if code >= 400 else 0


def _h_release_create(directory: Path, args: dict, stdout) -> int:
    """``release create <tag> --verify-tag ...`` (REL-5, RT T1's call a):
    the tag is verified in the bare repository the way ``--verify-tag``
    does, the release is recorded, and the page's url is the answer."""
    state = read_state(directory)
    bare = Path(state.get("repo", ""))
    tag = args["words"][2] if len(args["words"]) > 2 else ""
    if not tag:
        _die("release create: no tag")
    done = _git(bare, "rev-parse", "--verify", "--quiet",
                f"refs/tags/{tag}", check=False)
    if done.returncode != 0:
        _die(f"release create {tag}: --verify-tag: no such tag in the repository")
    if tag in (state.get("release") or {}):
        # the host's own answer for a second create of one release, which
        # the page part's kill point rides on (5.2)
        _die(f"release create {tag}: already exists")
    slug = args.get("R", "acme/tally")
    url = f"https://github.com/{slug}/releases/tag/{tag}"
    update_state(directory, lambda s: s.setdefault("release", {}).update(
        {tag: {"url": url, "title": args.get("title", ""),
               "notes": args.get("body", "")}}))
    stdout.write(url + "\n")
    return 0


def _h_release_view(directory: Path, args: dict, stdout) -> int:
    """``release view <tag> --json url,tagName`` (T1's call b): the recorded
    release, or a row of the state's ``view`` when the scenario stands one
    in (rl::blind: no url, another tagName)."""
    state = read_state(directory)
    tag = args["words"][2] if len(args["words"]) > 2 else ""
    release = (state.get("release") or {}).get(tag)
    if release is None:
        _die(f"release view {tag}: not found")
    url = str(release.get("url", ""))
    name = str(release.get("tag_name", tag))
    view = state.get("view") or {}
    url = str(view.get("url", url))
    name = str(view.get("tag_name", name))
    stdout.write(json.dumps({"url": url, "tagName": name}) + "\n")
    return 0


for _key, _fn in (
    (("pr", "list"), _h_list),
    (("pr", "view"), _h_view),
    (("pr", "create"), _h_create),
    (("pr", "checks"), _h_checks),
    (("pr", "merge"), _h_merge),
    (("pr", "close"), _h_close),
    (("release", "create"), _h_release_create),
    (("release", "view"), _h_release_view),
    (("test", "sleep"), _h_sleep),
    (("api",), _h_api),
):
    HANDLERS[_key] = _fn


# ----------------------------------------------------------------- parsing ---


def _parse(argv: list[str]) -> dict:
    args: dict = {"words": []}
    rest = argv[:]
    while rest:
        one = rest.pop(0)
        if one in ("--head", "--base", "--state", "--json", "--title", "--subject",
                   "--body", "--body-file", "--match-head-commit", "--notes-file",
                   "-R"):
            if not rest:
                _die(f"{one} needs a value")
            args[one.lstrip("-").replace("-", "_")] = rest.pop(0)
        elif one in ("--squash", "--merge"):
            args["strategy"] = one.lstrip("-")
        elif one.startswith("-"):
            args.setdefault("flags", []).append(one)
        else:
            args["words"].append(one)
    return args


def _body_of(args: dict) -> str:
    path = args.get("body_file", "")
    if not path or path == "-":
        return args.get("body", "")
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        _die(f"--body-file {path}: {exc}")
        return ""


def _fails(directory: Path, argv: list[str]) -> tuple[int, str] | None:
    state = read_state(directory)
    text = " ".join(argv)
    for rule in state.get("fails", []):
        if all(str(word) in text for word in rule.get("words", [])):
            return int(rule.get("exit", 1)), str(rule.get("stderr", "refused by the test double"))
    return None


def main(argv: list[str]) -> int:
    directory = _state_dir()
    _log(directory, argv)
    args = _parse(argv)
    words = tuple(args["words"][:2])
    handler = HANDLERS.get(words)
    if handler is None and words:
        # a one-word key: `api` answers every path through one row
        handler = HANDLERS.get((words[0],))
    if handler is None:
        sys.stderr.write("unsupported in the test double\n")
        return 1
    failed = _fails(directory, argv)
    if failed is not None:
        sys.stderr.write(failed[1].rstrip() + "\n")
        return failed[0]
    if "body_file" in args:
        args["body"] = _body_of(args)
    if "head" in args and words == ("pr", "create"):
        bare = Path(read_state(directory).get("repo", ""))
        if bare.is_dir():
            args["head_oid"] = _git(bare, "rev-parse", f"refs/heads/{args['head']}").stdout.strip()
    if words[0] == "pr" and words[1] in ("view", "merge", "checks", "close"):
        if len(args["words"]) < 3:
            _die(f"{words[1]} needs a pull request number")
        args["number"] = int(args["words"][2])
    return handler(directory, args, sys.stdout)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

"""The double's control plane (plan delivery-pr.md 3.6): what a test flips
while the double is not running. The state directory is the one
``GH_DOUBLE_STATE`` names: ``state.json`` written here, ``log.jsonl`` read
back, the bare repository's path inside the state."""

from __future__ import annotations

import json
from pathlib import Path

from . import gh_double

State = Path


def seed(directory, repo, *, name: str = "acme/tally") -> None:
    """Prepare a state directory for the bare repository at ``repo``."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "log.jsonl").touch(exist_ok=True)
    gh_double.write_state(directory, {"repo": str(repo), "name": name, "next_number": 1})


def read(directory) -> dict:
    return gh_double.read_state(Path(directory))


def force(directory, **fields) -> None:
    """Force fields of one pull request: ``number`` names it, the rest are
    written (``state``, ``merged``, ``mergeable``, ``body``, ...). A forced
    ``mergeable`` pins it; the double stops recomputing the trial merge."""
    number = int(fields.pop("number"))

    def mutate(state: dict) -> dict:
        pull = gh_double._pull_of(state, number)
        if pull is None:
            raise AssertionError(f"the double holds no pull request {number}")
        if "mergeable" in fields:
            pull["pinned_mergeable"] = fields.pop("mergeable")
        pull.update(fields)
        return state

    gh_double.update_state(Path(directory), mutate)


def pin_next(directory, mergeable: str) -> None:
    """Pin the ``mergeable`` of the pull request the double creates next."""
    def mutate(state: dict) -> dict:
        state["pin_next_mergeable"] = mergeable
        return state

    gh_double.update_state(Path(directory), mutate)


def set_checks(directory, answers: dict) -> None:
    """``{ "<number>": [ {name, bucket, link}, ... ] }`` answers of
    ``pr checks``."""
    number = str(int(next(iter(answers)))) if len(answers) == 1 else None

    def mutate(state: dict) -> dict:
        table = state.setdefault("checks", {})
        if number is not None:
            table[number] = list(answers[next(iter(answers))])
        else:
            for key, value in answers.items():
                table[str(int(key))] = list(value)
        return state

    gh_double.update_state(Path(directory), mutate)


def fail(directory, words, exit: int, stderr: str) -> None:
    """From now on a call carrying every word of ``words`` exits ``exit``
    with ``stderr`` on standard error."""

    def mutate(state: dict) -> dict:
        state.setdefault("fails", []).append(
            {"words": list(words), "exit": int(exit), "stderr": stderr}
        )
        return state

    gh_double.update_state(Path(directory), mutate)


def clear_fails(directory) -> None:
    """Drop every failure rule, keeping the pull requests and their answers:
    the remedy that reruns the same pull request (WR-delivery-pr-18)."""

    def mutate(state: dict) -> dict:
        state["fails"] = []
        return state

    gh_double.update_state(Path(directory), mutate)


def set_body(directory, number: int, text: str) -> None:
    force(directory, number=int(number), body=text)


def calls(directory) -> list:
    """Every logged call, in order: ``{argv, cwd}``."""
    path = Path(directory) / "log.jsonl"
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def set_api(directory, answers: dict) -> None:
    """Answers of ``api -i <path>`` (plan doctor.md 3.4): each key a path,
    each value ``[<status>, <body>]``. A path with no entry answers 404 with
    the tool's not-found object; a login fault is set with ``fail``."""
    def mutate(state: dict) -> dict:
        table = state.setdefault("api", {})
        for path, value in answers.items():
            table[path] = [str(value[0]), value[1]]
        return state

    gh_double.update_state(Path(directory), mutate)

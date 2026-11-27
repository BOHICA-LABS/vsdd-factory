"""X2: the release decision through the real ``ref`` and digest, the stored
status read by ``_CLOSABLE``, and the close through the real command
(promise P1, RESOLUTIONS-state.md section 3).

Runs only on a stack that holds seam 1, ``records-locks`` and ``cycles``."""

from __future__ import annotations

import subprocess

from tests.unit.state_fixtures import make_project
from vsdd.cli import dispatch
from vsdd.state import decisions, digests
from vsdd.state import cycles

REF = "refs/heads/develop"


class _Out:
    def write(self, text: str) -> None:
        pass

    def flush(self) -> None:
        pass


def _run(root, *argv):
    out, err = _Out(), _Out()
    code = dispatch.main(
        ["-C", str(root), *argv], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(root.parent)},
    )
    return code


def test_x2_release_ref_and_stored_status(tmp_path):
    root = make_project(tmp_path)

    # The release decision opened with the real ``ref`` and its
    # ``digests.release_digest``, then approved by ``vsdd decide``.
    digest = digests.release_digest(root, REF)
    decisions.decision_open(
        root, cycle="product-1", kind="release", packet="Release 1.0.0.", ref=REF, digest=digest
    )
    assert _run(root, "decide", "release@product-1", "approve") == 0

    # The promise: the computed status reads approved while the ref stands.
    assert decisions.decision_status(root, "release@product-1") == "approved"
    assert decisions.decision_read(root, "release@product-1")["status"] == "approved"

    # One commit on the ref: the computed status reads stale and the stored
    # status stays approved.
    (root / "late.txt").write_text("late\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=a@b", "-c", "user.name=x",
         "commit", "-qm", "late"],
        check=True, capture_output=True,
    )
    assert decisions.decision_status(root, "release@product-1") == "stale"
    assert decisions.decision_read(root, "release@product-1")["status"] == "approved"

    # The command closes on the STORED status, never the computed one: the
    # break reads decision_status in _CLOSABLE and fails here.
    code = _run(root, "cycle", "close", "--cycle", "product-1", "--version", "1.0.0")
    assert code == 0
    record = cycles.cycle_read(root, "product-1")
    assert record["version"] == "1.0.0"
    assert record["closed"] and record["archive_commit"]

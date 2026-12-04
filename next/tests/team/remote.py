"""The remote's faults (plan team-harness 3.2, 5.2, 5.3).

One rule a phase: ``pre`` (``decline``, ``hold``), ``post`` (``outlast``),
``fetch`` for each clone. A rule is a directory ``ctl/<phase>/`` of one-line
files, renamed into place; the control directory needs no lock, because
every file has one writer and is only created.
"""

from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

from .harness import HarnessError, pid_live

_POLL = 0.05
CLEAR_BOUND = 30.0


def _ref_ok(ref: str) -> bool:
    return ref == "*" or ref.startswith("refs/heads/")


class Hold:
    """The handle of one armed rule: its waiting markers, its release."""

    def __init__(self, directory: Path):
        self.directory = Path(directory)

    def _count(self) -> int:
        waiting = self.directory / "waiting"
        if not waiting.is_dir():
            return 0
        live = 0
        for marker in sorted(waiting.iterdir()):
            try:
                pid = int(marker.name)
            except ValueError:
                continue
            # the hold's live markers read the harness's one liveness
            # reader: a zombie of the container's is no live hook
            if not pid_live(pid):
                continue
            live += 1
        return live

    def waiting(self) -> int:
        """The markers whose process is alive."""
        return self._count()

    def wait_for(self, count: int = 1, *, bound: float = 60.0):
        """Wait, within ``bound`` seconds, for ``count`` live markers — or
        for the barrier that met them: a trip can dissolve its markers
        faster than a poll's beat, so the trip itself is evidence the
        count was reached."""
        end = time.monotonic() + bound
        while time.monotonic() < end:
            if self._count() >= count or self.tripped():
                return
            time.sleep(_POLL)
        raise HarnessError(
            "not_reached", f"{self.directory}: {count} markers within {bound} s"
        )

    def release(self):
        (self.directory / "release").touch()

    def tripped(self) -> bool:
        return (self.directory / "tripped").exists()

    def tripped_held(self) -> "int | None":
        """How many live markers the barrier saw when it tripped."""
        marker = self.directory / "tripped.held"
        if not marker.exists():
            return None
        return int(marker.read_text(encoding="utf-8").strip() or 0)

    def overran(self) -> bool:
        return (self.directory / "overran").exists()


class Remote:
    """The bare repository and its control directory."""

    def __init__(self, team):
        self.team = team
        self.bare = Path(team.bare)
        self.ctl = Path(team.ctl)
        self._cleared_overran: "list[str]" = []

    # -- the state of the bare repository -----------------------------------

    def head(self, branch: str) -> "str | None":
        """The branch's head read in the bare repository, or ``None``."""
        done = subprocess.run(
            ["git", "rev-parse", "--verify", "-q", f"refs/heads/{branch}"],
            cwd=str(self.bare), env=self.team._env(),
            capture_output=True, text=True,
        )
        return done.stdout.strip() or None if done.returncode == 0 else None

    # -- the rules ------------------------------------------------------------

    def arm_fetch(self, name: str, *, seconds=None) -> Path:
        """Arm the fetch rule of one clone (3.2): the fetch phase directory
        ``fetch-<name>`` through the same ``_arm`` as every other phase."""
        line = " ".join(
            one for one in ("hold", "" if seconds is None else str(int(seconds)), "*") if one
        )
        self._arm(f"fetch-{name}", line)
        return self.ctl / f"fetch-{name}"

    def _arm(self, phase: str, line: str):
        """Arm one rule: refuse while a live marker waits (5.3), remove the
        old rule and every signal of it, then rename the new rule in."""
        directory = self.ctl / phase
        token = self.ctl / ".team-harness"
        if directory.exists():
            if not token.is_file() or token.read_text(encoding="utf-8") != self.team.token:
                raise HarnessError("hold_in_use", f"{directory} is not the team's")
            hold = Hold(directory)
            if hold.waiting() > 0:
                raise HarnessError(
                    "hold_in_use", f"{directory} has a live marker"
                )
        directory.mkdir(parents=True, exist_ok=True)
        # the signals of a former rule do not govern a new one
        for name in ("rule", "release", "tripped", "tripped.held"):
            (directory / name).unlink(missing_ok=True)
        staged = directory / "rule.tmp"
        staged.write_text(line + "\n", encoding="utf-8")
        staged.rename(directory / "rule")
        return Hold(directory)

    def decline(self, ref: str = "*", *, message: str = "declined by the remote"):
        if not _ref_ok(ref):
            raise HarnessError("bad_ref", ref)
        return self._arm("pre", f"decline {message} {ref}")

    def hold(self, ref: str = "*", *, barrier=None, seconds=None):
        if not _ref_ok(ref):
            raise HarnessError("bad_ref", ref)
        if barrier is not None:
            argument = f"b{int(barrier)}"
        elif seconds is not None:
            argument = str(int(seconds))
        else:
            argument = ""
        return self._arm("pre", " ".join(one for one in ("hold", argument, ref) if one))

    def outlast(self, ref: str = "*", *, seconds=None):
        if not _ref_ok(ref):
            raise HarnessError("bad_ref", ref)
        argument = "" if seconds is None else str(int(seconds))
        return self._arm("post", " ".join(one for one in ("outlast", argument, ref) if one))

    def clear(self):
        """Release every hold, wait bounded for the waiting hooks to go,
        then remove every phase directory whole (5.2, ``close``): after the
        clear the hook sees no phase directory and every push passes. Every
        phase's release is written before any phase is waited on, so a phase
        that times out leaves none of the later phases unreleased
        (WR-team-harness-C1-1); the overran markers are harvested for
        ``take_overran`` before the directory goes."""
        if not self.ctl.is_dir():
            return
        phases = [phase for phase in sorted(self.ctl.iterdir()) if phase.is_dir()]
        for phase in phases:
            (phase / "release").touch()
        problem: "HarnessError | None" = None
        for phase in phases:
            hold = Hold(phase)
            end = time.monotonic() + CLEAR_BOUND
            live = hold.waiting()
            while live > 0 and time.monotonic() < end:
                time.sleep(_POLL)
                live = hold.waiting()
            if live > 0:
                if problem is None:
                    problem = HarnessError(
                        "clear_timeout",
                        f"{phase.name}: {live} live marker(s) {CLEAR_BOUND} s "
                        "after the release",
                    )
                continue
            if (phase / "overran").exists():
                self._cleared_overran.append(phase.name)
                (phase / "overran").unlink(missing_ok=True)
            shutil.rmtree(phase)
        if problem is not None:
            raise problem

    def take_overran(self) -> "str | None":
        """The phase that overran, if one did; its marker is taken."""
        if self._cleared_overran:
            return self._cleared_overran.pop(0)
        if not self.ctl.is_dir():
            return None
        for phase in sorted(self.ctl.iterdir()):
            marker = phase / "overran"
            if marker.exists():
                marker.unlink(missing_ok=True)
                return phase.name
        return None

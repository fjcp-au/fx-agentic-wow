"""
The `ps` call and the process parsing shared by list-processes and top-processes (both are read-only)
"""

from __future__ import annotations

import os
import subprocess

from dataclasses import dataclass
from typing      import Self


type PID = int


@dataclass(frozen=True)
class Process:
    """
    pid, ppid and the command are always read; `fields` holds the other columns asked for, in the order asked
    """
    pid:     PID
    ppid:    PID
    command: str
    fields:  tuple[str, ...]

    @classmethod
    def all(cls, columns: tuple[str, ...], command: str = "command") -> list[Self]:
        """
        Every process, with the named `ps` columns (such as "etime") in `fields`; a failing `ps` raises;
        `command` is the last column read: "comm" gives the executable alone, never the arguments
        """
        spec = ",".join(["pid=", "ppid=", *(f"{column}=" for column in columns), f"{command}="])
        out  = subprocess.run(["/bin/ps", "-axww", "-o", spec], capture_output=True, text=True, encoding="utf-8", check=True).stdout
        return [p for line in out.splitlines() if (p := cls.from_line(line, len(columns)))]

    @classmethod
    def from_line(cls, line: str, width: int) -> Self | None:
        parts = line.split(None, width + 2)

        if len(parts) < width + 3 or not parts[0].isdigit() or not parts[1].isdigit():
            return None

        return cls(int(parts[0]), int(parts[1]), parts[-1], tuple(parts[2:-1]))

    @staticmethod
    def own(processes: list[Process]) -> set[PID]:
        """
        This script and the `ps` it ran, so they neither match their own filter nor top a ranking
        """
        me = os.getpid()
        return {me} | {p.pid for p in processes if p.ppid == me}


def clip(command: str, limit: int) -> str:
    return command if len(command) <= limit else command[:limit] + " …"

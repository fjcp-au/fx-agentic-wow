"""
A stand-in for subprocess.run that replays recorded output, for the scripts that drive cargo and git
"""

import subprocess
import sys

from collections.abc import Callable
from dataclasses     import dataclass, field
from pathlib         import Path
from typing          import Any, Self

import pytest

from _qos import PREFIX


FIXTURES = Path(__file__).parent / "fixtures"

type Command  = list[str]
type ExitCode = int


@dataclass
class Reply:
    code:   ExitCode                  = 0
    text:   str                       = ""
    effect: Callable[[], None] | None = None

    @classmethod
    def from_fixture(cls, name: str, code: ExitCode) -> Self:
        return cls(code, (FIXTURES / name).read_text(encoding="utf-8"))


@dataclass
class FakeProcesses:
    """
    Each command gets the reply of the first fragment found in its text (oldest registered first), else an empty success;
    the text goes to the command's stdout, whether that is a pipe, a log file or the terminal
    """
    replies:  dict[str, Reply] = field(default_factory=dict)
    commands: list[Command]    = field(default_factory=list)
    cwds:     list[Any]        = field(default_factory=list)
    envs:     list[Any]        = field(default_factory=list)

    def reply(self, fragment: str, reply: Reply) -> None:
        self.replies[fragment] = reply

    def override(self, fragment: str, reply: Reply) -> None:
        """
        Answer the fragment before every other one, replacing its earlier reply
        """
        self.replies = {fragment: reply, **{key: value for key, value in self.replies.items() if key != fragment}}

    def ran(self, fragment: str) -> list[Command]:
        return [command for command in self.commands if fragment in " ".join(command)]

    def __call__(self, command: Command, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        command = command[len(PREFIX):] if command[:len(PREFIX)] == PREFIX else command  # the priority prefix is the scripts' own: tests see the command it wraps
        self.commands.append(command)
        self.cwds.append(kwargs.get("cwd"))
        self.envs.append(kwargs.get("env"))

        reply = next((r for fragment, r in self.replies.items() if fragment in " ".join(command)), Reply())

        if reply.effect:
            reply.effect()

        if kwargs.get("capture_output") or kwargs.get("stdout") == subprocess.PIPE:
            return subprocess.CompletedProcess(command, reply.code, stdout=reply.text, stderr="")

        out = kwargs.get("stdout") or sys.stdout
        out.write(reply.text)
        out.flush()
        return subprocess.CompletedProcess(command, reply.code)


@pytest.fixture
def processes(monkeypatch: pytest.MonkeyPatch) -> FakeProcesses:
    fake = FakeProcesses()
    monkeypatch.setattr(subprocess, "run", fake)
    return fake

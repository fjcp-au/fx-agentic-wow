"""
Start a worker by command, over maha's loopback client protocol (`queue-start`): no model call.

The sharing token is read from the Keychain and goes to 127.0.0.1 only, in the Authorization header.
"""

import ctypes
import http.client
import json
import os
import re
import subprocess
import sys

from argparse    import ArgumentParser
from dataclasses import dataclass
from pathlib     import Path
from typing   import Any, Callable, Self

import _backlog as backlog

type Reply = dict[str, Any]

HOST          = "127.0.0.1"
PORT_FILE     = ".macrospace/share-port.local"
KEYCHAIN_ARGV = ["security", "find-generic-password", "-s", "au.fjcp.fx-macroscope.publish", "-a", "mac", "-w"]
PLAIN_NAME    = re.compile(r"[A-Za-z0-9][A-Za-z0-9+._-]*")
ROLE_NAME     = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
TIERS         = ("large", "medium", "small")
TIMEOUT       = 200  # above maha's 195 s hold on a queue-start reply (114440)
TOKEN_TIMEOUT = 30   # the Keychain read, which may put a prompt up

# reasons of a refusal that maha did not give: the pass (queue_fill) sorts failures by them
NO_TOKEN  = "no-token"
NO_PORT   = "no-port"
NO_STREAM = "no-stream"
TIMED_OUT = "timeout"


class Refused(Exception):
    """
    A start that did not happen; `reason` is maha's kebab-case `StartRefusal` (name-taken, microspace-full, bad-provider, ...) or one of this module's own (timeout, no-token, no-port, no-stream); "" when it is none of them.
    """

    def __init__(self, message: str, reason: str = "") -> None:
        super().__init__(message)
        self.reason = reason


def main(argv: list[str]) -> int:
    args = parser().parse_args(argv)
    try:
        address, session = start(args.name, args.role, args.tier, args.microspace, args.task, port_of())
    except (Refused, OSError, ValueError) as error:
        print(f"refused: {error}")
        return 1
    print(f"started {address} (session {session})")
    return 0


def parser() -> ArgumentParser:
    cli = ArgumentParser(prog="worker-start")
    cli.add_argument("--name",       required=True)
    cli.add_argument("--role",       required=True)
    cli.add_argument("--tier",       default="")
    cli.add_argument("--microspace", required=True)
    cli.add_argument("--task",       default="")
    return cli


def start(name: str, role: str, tier: str, microspace: str, task: str, port: int, token: Callable[[], str] | str | None = None) -> tuple[str, str]:
    """
    Start one agent and return its address and session id; maha leaves it running with no watcher and sends the task at its first prompt.
    An empty `tier` leaves the role's own; `token` is the token itself (read once by a caller that starts many), or a reader of it.
    """
    request = checked(name, role, tier, microspace, task)
    secret  = token if isinstance(token, str) else (token or keychain_token)()
    with Client(port, secret) as client:
        reply = client.request(request)
    match reply.get("type"):
        case "agent-started":
            return str(reply["address"]), str(reply["session"])
        case "start-refused":
            active = reply.get("active") or []
            raise Refused(f"{reply.get('reason')}: {reply.get('detail')}" + (f" ({len(active)} agents active)" if active else ""), str(reply.get("reason") or ""))
        case _:
            raise Refused(str(reply.get("error") or reply))


def checked(name: str, role: str, tier: str, microspace: str, task: str) -> Reply:
    if not PLAIN_NAME.fullmatch(name):
        raise Refused(f"{name!r} is not a plain agent name")
    if not ROLE_NAME.fullmatch(role):
        raise Refused(f"{role!r} is not a role name")
    if tier and tier not in TIERS:
        raise Refused(f"{tier!r} is not a tier ({', '.join(TIERS)})")
    if not PLAIN_NAME.fullmatch(microspace):
        raise Refused(f"{microspace!r} is not a microspace's mail code")
    request: Reply = {"type": "queue-start", "req": "1", "microspace": microspace, "name": name, "role": role}
    if tier:
        request["tier"] = tier
    if task:
        request["task"] = task
    return request


class Client:
    """
    One maha client on loopback: a stream held open for its id, and requests posted for it.
    The stream's response must stay referenced until the client leaves: freeing it closes the stream.
    """

    def __init__(self, port: int, token: str) -> None:
        self.port    = port
        self.headers = {"Authorization": f"Bearer {token}"}
        self.stream  = http.client.HTTPConnection(HOST, port, timeout=TIMEOUT)
        self.id      = ""
        self.response: http.client.HTTPResponse | None = None

    def __enter__(self) -> Self:
        self.stream.request("GET", "/v1/stream", headers=self.headers)
        self.response = self.stream.getresponse()
        if self.response.status != 200:
            self.stream.close()
            raise Refused(f"maha answered {self.response.status} to the stream (is the token current?)", NO_STREAM)
        self.id = str(json.loads(self.response.readline())["client"])
        return self

    def __exit__(self, *exc: object) -> None:
        try:
            leave = http.client.HTTPConnection(HOST, self.port, timeout=TIMEOUT)
            leave.request("DELETE", f"/v1/stream?client={self.id}", headers=self.headers)
            leave.getresponse().read()
            leave.close()
        finally:
            if self.response is not None:
                self.response.close()
            self.stream.close()

    def request(self, body: Reply) -> Reply:
        """
        The reply to one request; maha holds a queue-start's reply up to 195 seconds, so a 504 is rare and means the agent may still come up.
        """
        post = http.client.HTTPConnection(HOST, self.port, timeout=TIMEOUT)
        try:
            post.request("POST", f"/v1/request?client={self.id}", body=json.dumps(body), headers={**self.headers, "Content-Type": "application/json"})
            response = post.getresponse()
            data     = response.read()
        finally:
            post.close()
        if response.status == 504:
            raise Refused("maha gave no answer in time: the agent may still come up, check before starting it again", TIMED_OUT)
        if response.status != 200:
            raise Refused(f"maha answered {response.status}: {data.decode(errors='replace')[:200]}")
        return json.loads(data)


@dataclass(frozen=True)
class Presence:
    """
    112945: what maha's `conversations` listing says of one agent package: whether a session (or another MICA) runs it, who stopped it and why, and when its last turn began.
    """
    live:        bool = False
    stopped_by:  str  = ""  # "" when not stopped
    stop_cause:  str  = ""  # "" or "red-alert"
    self_stop:   bool = False  # stopped by its own address (`CODE/STAMP`)
    last_active: int  = 0  # epoch seconds, as maha sends it; 0 when unknown

    @property
    def stopped(self) -> bool:
        return bool(self.stopped_by)


def agent_presence(client: "Client", macrospace: Path, location: str, code: str) -> dict[Path, Presence]:
    """
    112945: the listing's every package in a microspace, from maha's `conversations` reply; any failure gives none.
    A stop counts only in state `stopped`; it is the agent's own when `by` is its address (`CODE/STAMP`, the listing's own `stamp`).
    """
    try:
        reply = client.request({"type": "conversations", "req": "1", "location": location})
    except (Refused, OSError, TimeoutError):
        return {}
    found: dict[Path, Presence] = {}
    for entry in reply.get("items") or []:
        stop, package = entry.get("stop") or {}, entry.get("package")
        if not package:
            continue
        by = str(stop.get("by") or "?") if stop.get("state") == "stopped" else ""
        found[(macrospace / location / str(package)).resolve()] = Presence(
            live=bool(entry.get("session")) or entry.get("active_elsewhere") is True,
            stopped_by=by,
            stop_cause=str(stop.get("cause") or "") if by else "",
            self_stop=bool(by and entry.get("stamp") and by == f"{code}/{entry['stamp']}"),
            last_active=entry["last_active"] if isinstance(entry.get("last_active"), int) and not isinstance(entry.get("last_active"), bool) else 0,
        )
    return found


def agent_stops(client: "Client", macrospace: Path, location: str, code: str) -> set[Path]:
    """
    082129: the packages in a microspace whose agent stopped itself; a stop by the human or by another agent was meant.
    """
    return {path for path, each in agent_presence(client, macrospace, location, code).items() if each.self_stop}


def sandboxed() -> bool:
    """
    053633: true when this process runs inside the macOS sandbox, which can't read the Keychain; false when it can't tell.
    """
    try:
        check          = ctypes.CDLL("/usr/lib/libSystem.B.dylib").sandbox_check
        check.restype  = ctypes.c_int
        check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        return check(os.getpid(), None, 0) != 0
    except (OSError, AttributeError):
        return False


def keychain_token() -> str:
    try:
        done = subprocess.run(KEYCHAIN_ARGV, capture_output=True, text=True, timeout=TOKEN_TIMEOUT)
    except subprocess.TimeoutExpired as error:
        raise Refused("can't read maha's sharing token from the Keychain: it took too long", NO_TOKEN) from error
    if done.returncode != 0 or not done.stdout.strip():
        raise Refused("can't read maha's sharing token from the Keychain", NO_TOKEN)
    return done.stdout.strip()


def port_of(root: Path | None = None) -> int:
    """
    The share port maha keeps in the macrospace's `.macrospace/share-port.local` while it shares, found by walking up from the microspace.
    """
    here = (root or Path(os.environ.get("MICA_MICROSPACE_ROOT", "."))).resolve()
    for folder in (here, *here.parents):
        path = folder / PORT_FILE
        if path.is_file():
            try:
                return int(backlog.read_nofollow(path).strip())
            except OSError as error:
                raise Refused(f"can't read maha's port from {path}: {error}", NO_PORT) from error
            except ValueError as error:
                raise Refused(f"can't read maha's port from {path}: it is not a number", NO_PORT) from error
        if path.parent.is_dir():
            break  # the port file belongs to the nearest macrospace
    raise Refused("maha is not sharing: no .macrospace/share-port.local (start sharing in FXMacroscope)", NO_PORT)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

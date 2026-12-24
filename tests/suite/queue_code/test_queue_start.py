"""
Tests for queue_start (once the worker-start script), against a stand-in maha on loopback that answers as maha's protocol.md says `queue-start` does (024738): only the Keychain call is replaced.
"""

import sys
import json
import runpy
import select
import socket
import subprocess
import threading
import time

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib     import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queue_start as ws  # noqa: E402


SCRIPT = Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts" / "_queue_start.py"
TOKEN  = "tok-123"
STARTED = {"type": "agent-started", "req": "1", "address": "arch/bli-164855-engineer", "session": "s9"}




class Maha:
    """
    A stand-in harness: records every request and answers a queue-start with the reply it is given.
    """

    def __init__(self, stream_status: int = 200, reply: dict | None = None, post_status: int = 200, delay: float = 0) -> None:
        self.delay         = delay
        self.stream_status = stream_status
        self.reply         = reply if reply is not None else STARTED
        self.post_status   = post_status
        self.requests: list[tuple[str, str, str | None, dict | None]] = []
        self.left          = threading.Event()
        self.done          = threading.Event()
        self.stream: socket.socket | None = None
        self.ended         = False
        maha               = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): ...

            def auth(self) -> str | None:
                return self.headers.get("Authorization")

            def do_GET(self):
                maha.requests.append(("GET", self.path, self.auth(), None))
                self.send_response(maha.stream_status)
                if maha.stream_status != 200:
                    self.end_headers()
                    return
                self.send_header("Transfer-Encoding", "chunked")
                self.send_header("Connection", "close")
                self.end_headers()
                maha.stream = self.connection
                line = b'{"type":"client","client":7,"resumed":false}\n'
                self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line))
                self.wfile.flush()
                maha.left.wait(10)
                self.connection.settimeout(2)
                try:
                    while self.connection.recv(4096):
                        pass
                    maha.ended = True
                except OSError:
                    pass
                finally:
                    maha.done.set()

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                maha.requests.append(("POST", self.path, self.auth(), body))
                if maha.stream_closed():
                    self.send_response(409)
                    data = b"client 7's stream is closed: open it again"
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                time.sleep(maha.delay)
                self.send_response(maha.post_status)
                data = json.dumps(maha.reply).encode() if maha.post_status == 200 else b"no"
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_DELETE(self):
                maha.requests.append(("DELETE", self.path, self.auth(), None))
                maha.left.set()
                self.send_response(204)
                self.end_headers()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port   = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.left.set()
        self.server.shutdown()
        self.server.server_close()

    def stream_closed(self) -> bool:
        if self.stream is None or self.left.is_set():
            return False
        readable, _, _ = select.select([self.stream], [], [], 0)
        return bool(readable) and self.stream.recv(1, socket.MSG_PEEK) == b""

    def posts(self) -> list[dict]:
        return [body for method, _, _, body in self.requests if method == "POST"]


def start(maha: Maha, task: str = "", **over) -> tuple[str, str]:
    args = dict(name="bli-164855-engineer", role="coding", tier="medium", microspace="arch")
    args.update(over)
    return ws.start(args["name"], args["role"], args["tier"], args["microspace"], task, maha.port, token=lambda: TOKEN)


def test_leaving_closes_the_stream_kept_by_the_client():
    with Maha() as maha:
        with ws.Client(maha.port, TOKEN) as client:
            client.request({"type": "queue-start", "req": "1"})
        assert maha.done.wait(5)
        assert maha.ended
        assert client.response is not None


def test_starts_an_agent_with_name_role_and_tier():
    with Maha() as maha:
        assert start(maha) == ("arch/bli-164855-engineer", "s9")
    assert maha.posts() == [{"type": "queue-start", "req": "1", "microspace": "arch", "name": "bli-164855-engineer", "role": "coding", "tier": "medium"}]


def test_no_starter_is_ever_sent():
    with Maha() as maha:
        start(maha, task="do it")
    assert "starter" not in maha.posts()[0]


def test_the_task_goes_in_the_start_request():
    with Maha() as maha:
        start(maha, task="do 164855")
    assert maha.posts() == [{"type": "queue-start", "req": "1", "microspace": "arch", "name": "bli-164855-engineer", "role": "coding", "tier": "medium", "task": "do 164855"}]


def test_every_request_carries_the_bearer_token_and_the_client_leaves():
    with Maha() as maha:
        start(maha)
    assert {auth for _, _, auth, _ in maha.requests} == {f"Bearer {TOKEN}"}
    assert [(method, path) for method, path, _, _ in maha.requests] == [("GET", "/v1/stream"), ("POST", "/v1/request?client=7"), ("DELETE", "/v1/stream?client=7")]


@pytest.mark.parametrize("reason", ["name-taken", "not-offered", "unknown-microspace", "other"])
def test_a_refusal_gives_maha_s_reason_and_detail(reason):
    with Maha(reply={"type": "start-refused", "req": "1", "reason": reason, "detail": "why"}) as maha:
        with pytest.raises(ws.Refused, match=f"^{reason}: why$"):
            start(maha)


def test_a_full_microspace_says_how_many_are_active():
    reply = {"type": "start-refused", "req": "1", "reason": "microspace-full", "detail": "cap", "active": [{"name": "a"}, {"name": "b"}]}
    with Maha(reply=reply) as maha:
        with pytest.raises(ws.Refused, match=r"microspace-full: cap \(2 agents active\)"):
            start(maha)


def test_an_error_reply_is_shown():
    with Maha(reply={"type": "error", "error": "bad request"}) as maha:
        with pytest.raises(ws.Refused, match="bad request"):
            start(maha)


def test_a_reply_of_another_shape_is_shown():
    with Maha(reply={"type": "weird"}) as maha:
        with pytest.raises(ws.Refused, match="weird"):
            start(maha)


def test_a_bad_token_is_reported():
    with Maha(stream_status=401) as maha:
        with pytest.raises(ws.Refused, match="401 to the stream"):
            start(maha)


def test_a_slow_reply_still_ends_started(monkeypatch):
    monkeypatch.setattr(ws, "TIMEOUT", 5)
    with Maha(delay=0.5) as maha:
        assert start(maha) == ("arch/bli-164855-engineer", "s9")


def test_the_socket_timeout_is_above_mahas_hold_on_a_start_reply():
    assert ws.TIMEOUT > 195


def test_no_reply_in_time_says_the_agent_may_still_come_up():
    with Maha(post_status=504) as maha:
        with pytest.raises(ws.Refused, match="may still come up"):
            start(maha)


def test_a_post_status_that_is_not_200_is_reported():
    with Maha(post_status=409) as maha:
        with pytest.raises(ws.Refused, match="409"):
            start(maha)


@pytest.mark.parametrize("over, message", [
    ({"name": "-x"},              "not a plain agent name"),
    ({"name": "a/b"},             "not a plain agent name"),
    ({"role": "co ding"},         "not a role name"),
    ({"tier": "huge"},            "not a tier"),
    ({"microspace": "../other"},  "not a microspace's mail code"),
])
def test_bad_arguments_are_refused_before_any_request(over, message):
    with Maha() as maha:
        with pytest.raises(ws.Refused, match=message):
            start(maha, **over)
    assert maha.requests == []


def test_the_token_comes_from_the_keychain(monkeypatch):
    seen = []
    def run(argv, **kwargs):
        seen.append(argv)
        return subprocess.CompletedProcess(argv, 0, f"{TOKEN}\n", "")
    monkeypatch.setattr(ws.subprocess, "run", run)
    assert ws.keychain_token() == TOKEN
    assert seen == [["security", "find-generic-password", "-s", "au.fjcp.fx-macroscope.publish", "-a", "mac", "-w"]]


@pytest.mark.parametrize("code, out", [(44, ""), (0, "\n")])
def test_a_missing_keychain_item_is_refused(monkeypatch, code, out):
    monkeypatch.setattr(ws.subprocess, "run", lambda argv, **kw: subprocess.CompletedProcess(argv, code, out, ""))
    with pytest.raises(ws.Refused, match="Keychain"):
        ws.keychain_token()


def test_the_default_token_reader_is_the_keychain(monkeypatch):
    monkeypatch.setattr(ws, "keychain_token", lambda: TOKEN)
    with Maha() as maha:
        assert ws.start("bli-1-x", "coding", "small", "arch", "", maha.port)[1] == "s9"
    assert maha.requests[0][2] == f"Bearer {TOKEN}"


def test_the_port_comes_from_the_macrospaces_port_file(tmp_path, monkeypatch):
    (tmp_path / ".macrospace").mkdir()
    (tmp_path / ".macrospace" / "share-port.local").write_text("49152\n", encoding="utf-8")
    (tmp_path / "arch").mkdir()
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(tmp_path / "arch"))
    assert ws.port_of() == 49152


def test_a_given_root_is_searched_upward(tmp_path):
    (tmp_path / ".macrospace").mkdir()
    (tmp_path / ".macrospace" / "share-port.local").write_text("50001", encoding="utf-8")
    (tmp_path / "a" / "b").mkdir(parents=True)
    assert ws.port_of(tmp_path / "a" / "b") == 50001


def test_the_walk_stops_at_the_nearest_macrospace(tmp_path):
    (tmp_path / ".macrospace").mkdir()
    (tmp_path / ".macrospace" / "share-port.local").write_text("50001", encoding="utf-8")
    (tmp_path / "inner" / ".macrospace").mkdir(parents=True)
    with pytest.raises(ws.Refused, match="not sharing"):
        ws.port_of(tmp_path / "inner")


def test_no_port_file_means_maha_is_not_sharing(tmp_path):
    (tmp_path / ".macrospace").mkdir()
    with pytest.raises(ws.Refused, match="not sharing"):
        ws.port_of(tmp_path)


def test_a_bad_port_file_is_refused(tmp_path):
    (tmp_path / ".macrospace").mkdir()
    (tmp_path / ".macrospace" / "share-port.local").write_text("abc", encoding="utf-8")
    with pytest.raises(ws.Refused, match="can't read maha's port"):
        ws.port_of(tmp_path)


ARGS = ["--name", "bli-1-x", "--role", "coding", "--tier", "small", "--microspace", "arch"]


def test_main_prints_started_and_exits_0(monkeypatch, capsys):
    monkeypatch.setattr(ws, "start", lambda *a: ("arch/bli-1-x", "s4"))
    monkeypatch.setattr(ws, "port_of", lambda: 1)
    assert ws.main(ARGS) == 0
    assert capsys.readouterr().out == "started arch/bli-1-x (session s4)\n"


def test_main_prints_a_refusal_and_exits_1(monkeypatch, capsys):
    def refuse(*a):
        raise ws.Refused("name-taken: x")
    monkeypatch.setattr(ws, "start", refuse)
    monkeypatch.setattr(ws, "port_of", lambda: 1)
    assert ws.main(ARGS) == 1
    assert capsys.readouterr().out == "refused: name-taken: x\n"


def test_a_connection_failure_is_a_refusal(monkeypatch, capsys):
    monkeypatch.setattr(ws, "keychain_token", lambda: TOKEN)
    monkeypatch.setattr(ws, "port_of", lambda: 1)
    assert ws.main(ARGS) == 1
    assert capsys.readouterr().out.startswith("refused: ")


def test_a_refusal_carries_maha_s_reason():
    with Maha(reply={"type": "start-refused", "req": "1", "reason": "name-taken", "detail": "x"}) as maha:
        with pytest.raises(ws.Refused) as seen:
            start(maha)
    assert seen.value.reason == "name-taken"


def test_a_504_has_the_timeout_reason():
    with Maha(post_status=504) as maha:
        with pytest.raises(ws.Refused) as seen:
            start(maha)
    assert seen.value.reason == ws.TIMED_OUT


def test_a_bad_stream_has_the_no_stream_reason():
    with Maha(stream_status=401) as maha:
        with pytest.raises(ws.Refused) as seen:
            start(maha)
    assert seen.value.reason == ws.NO_STREAM


def test_a_missing_port_file_has_the_no_port_reason(tmp_path):
    (tmp_path / ".macrospace").mkdir()
    with pytest.raises(ws.Refused) as seen:
        ws.port_of(tmp_path)
    assert seen.value.reason == ws.NO_PORT


def test_a_keychain_that_never_answers_has_the_no_token_reason(monkeypatch):
    def run(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
    monkeypatch.setattr(ws.subprocess, "run", run)
    with pytest.raises(ws.Refused) as seen:
        ws.keychain_token()
    assert seen.value.reason == ws.NO_TOKEN
    assert ws.TOKEN_TIMEOUT < ws.TIMEOUT


def test_no_tier_leaves_the_role_s_own():
    with Maha() as maha:
        ws.start("bli-1-x", "coding", "", "arch", "", maha.port, token=TOKEN)
    assert "tier" not in maha.posts()[0]
    assert maha.requests[0][2] == f"Bearer {TOKEN}"


def test_run_as_a_script_exits_with_main(monkeypatch, tmp_path):
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(tmp_path))
    monkeypatch.setattr("sys.argv", ["worker-start", "--name=-x", "--role", "coding", "--tier", "small", "--microspace", "arch"])
    with pytest.raises(SystemExit) as exit:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert exit.value.code == 1


class FakeClient:
    """
    A client that answers a request with a reply, or raises it.
    """

    def __init__(self, reply):
        self.reply = reply
        self.sent  = []

    def request(self, body):
        self.sent.append(body)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


STAMP = "2026-12-18-100000+0800"


def entry(package, state="stopped", by=f"arch/{STAMP}"):
    return {"package": package, "stamp": STAMP, "stop": {"state": state, "by": by, "at": "2026-12-18T10:00:00+08:00"}}


def test_agent_stops_gives_the_packages_that_stopped_themselves(tmp_path):
    client = FakeClient({"type": "conversations", "items": [
        entry("bli-1-designer.agent"),
        entry("bli-2-designer.agent", by="felix"),
        entry("bli-3-designer.agent", by="arch/2026-12-18-110000+0800"),
        entry("bli-4-designer.agent", state="pending"),
        entry("bli-6-designer.agent", by="macs/" + STAMP),
        {"stop": {"state": "stopped", "by": "arch/x"}},
        {"package": "bli-5-designer.agent"},
    ]})
    assert ws.agent_stops(client, tmp_path, "arch", "arch") == {(tmp_path / "arch" / "bli-1-designer.agent").resolve()}
    assert client.sent == [{"type": "conversations", "req": "1", "location": "arch"}]


@pytest.mark.parametrize("reply", [ws.Refused("no"), OSError("down"), TimeoutError("slow"), {"type": "error"}])
def test_agent_stops_gives_nothing_on_a_failure(tmp_path, reply):
    assert ws.agent_stops(FakeClient(reply), tmp_path, "arch", "arch") == set()


def listed(package, session=None, elsewhere=None, last=1793833200, **stop):
    return {**entry(package, **stop), "session": session, "active_elsewhere": elsewhere, "last_active": last}


def test_112945_agent_presence_says_who_is_live_who_stopped_it_and_when_it_last_ran(tmp_path):
    client = FakeClient({"type": "conversations", "items": [
        listed("bli-1-designer.agent", session="s1", state="running", by=""),
        listed("bli-2-designer.agent", elsewhere=True, state="running", by=""),
        listed("bli-3-designer.agent", by="felix"),
        listed("bli-4-designer.agent", by=f"arch/{STAMP}"),
        {**listed("bli-5-designer.agent", by="felix"), "stop": {"state": "stopped", "by": "felix", "cause": "red-alert"}},
        {"stop": {"state": "stopped", "by": "arch/x"}},
    ]})
    found = ws.agent_presence(client, tmp_path, "arch", "arch")
    one, two, three, four, five = (found[(tmp_path / "arch" / f"bli-{n}-designer.agent").resolve()] for n in range(1, 6))
    assert (one.live, one.stopped) == (True, False) and two.live and not two.stopped
    assert (three.live, three.stopped_by, three.self_stop, three.last_active) == (False, "felix", False, 1793833200)
    assert four.self_stop and four.stopped and five.stop_cause == "red-alert"
    assert len(found) == 5


@pytest.mark.parametrize("reply", [ws.Refused("no"), OSError("down"), TimeoutError("slow"), {"type": "error"}])
def test_112945_agent_presence_gives_nothing_on_a_failure(tmp_path, reply):
    assert ws.agent_presence(FakeClient(reply), tmp_path, "arch", "arch") == {}

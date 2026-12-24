"""
Runs one board queue command (board, sweep, stalls, fill or retire) on a fixed interval, for FXMacroscope's harness (175800).

fx-macroharness runs this (declared in .microspace/services.toml), in the microspace's root, and restarts it when it
dies. No agent and no model call is involved, so a usage limit or a closed coord-code cannot stop it.

    _board-loop.py --every SECONDS --timeout SECONDS --mail ADDRESS --source repo|installed --command COMMAND

- a pass runs the command, kills its process group at the timeout, then waits for the next multiple of --every
- a pass that prints or fails is mailed to --mail, at most once per MAIL_GAP_SECONDS, the held ones counted in the next
- STREAK failed or timed-out passes in a row mail once; the loop goes on, since a restart would fail the same way
"""

import argparse
import os
import signal
import subprocess
import sys
import tempfile
import time

from pathlib import Path


MAIL_GAP_SECONDS = 300
STREAK           = 5
AGENT            = "2026-12-17-000000+0800-board-loop"   # queues.py reads the name, which is no item's engineer
SOURCES          = ("repo", "installed")


def log(text):
    print(time.strftime("%Y-%m-%d %H:%M:%S%z"), text, flush=True)


def command_line(source, command, microspace):
    # built here: the harness passes args with no shell, and its PATH may lack uv
    if source == "repo":
        return [sys.executable, str(Path(microspace) / "scripts" / "queues.py"), command]

    return [sys.executable, str(Path.home() / ".config" / "fx-agents" / "reported-scripts.local" / "queues.py"), "--command", command]


def run_pass(argv, timeout, cwd):
    """Returns (ok, output): ok is False for a non-zero exit or a timeout."""
    process = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)

    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass

        try:
            output, _ = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            output = ""

        return False, (output or "") + "\n(timed out after %d s and killed)" % timeout

    return process.returncode == 0, output or ""


def send_mail(address, subject, body):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "mail.md"
        path.write_text("---\nsubject: %s\n---\n\n%s\n" % (subject, body))

        try:
            result = subprocess.run(["fx-macromail", "send", "--address", address, "-i", str(path)], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as error:
            log("mail to %s failed: %s" % (address, error))
            return False

    if result.returncode != 0:
        log("mail to %s failed (%d): %s" % (address, result.returncode, (result.stdout + result.stderr).strip()[-300:]))

    return result.returncode == 0


class Loop:
    def __init__(self, options, send=send_mail, run=run_pass, clock=time.time):
        self.options   = options
        self.send      = send
        self.run       = run
        self.clock     = clock
        self.argv      = command_line(options.source, options.command, os.getcwd())
        self.failures  = 0
        self.since     = None
        self.last_mail = None
        self.held      = 0

    def name(self):
        return "board-" + self.options.command

    def mail(self, subject, body, now, force=False):
        if not force and self.last_mail is not None and now - self.last_mail < MAIL_GAP_SECONDS:
            self.held += 1
            return

        if self.held:
            body += "\n\n(%d earlier mail(s) held back in the last %d s)" % (self.held, MAIL_GAP_SECONDS)

        if self.send(self.options.mail, subject, body):
            self.last_mail = now
            self.held      = 0

    def once(self):
        now         = self.clock()
        ok, output  = self.run(self.argv, self.options.timeout, os.getcwd())
        text        = output.strip()

        if text:
            log(text)

        if ok:
            self.failures = 0
            self.since    = None
        else:
            self.failures += 1
            self.since     = self.since or time.strftime("%H:%M", time.localtime(now))

        if text or not ok:
            self.mail("%s: %s" % (self.name(), "failed" if not ok else "needs you"), text or "the pass failed with no output", now)

        if not ok and self.failures == STREAK:
            self.mail("%s: %d passes failed since %s" % (self.name(), STREAK, self.since), "See the process log of the %s row in FXMacroscope." % self.name(), now, force=True)

        return ok

    def next_start(self):
        every = self.options.every
        return (int(self.clock() // every) + 1) * every

    def forever(self):
        os.environ["MICA_AGENT"] = AGENT
        log("%s starting: %s every %d s" % (self.name(), " ".join(self.argv), self.options.every))

        while True:
            self.once()
            time.sleep(max(0, self.next_start() - self.clock()))


def parse(argv):
    parser = argparse.ArgumentParser(description="run a board queue command on an interval")
    parser.add_argument("--every",   type=int, required=True)
    parser.add_argument("--timeout", type=int, required=True)
    parser.add_argument("--mail",    required=True)
    parser.add_argument("--source",  choices=SOURCES, required=True)
    parser.add_argument("--command", required=True)
    return parser.parse_args(argv)


def main(argv):
    Loop(parse(argv)).forever()


if __name__ == "__main__":
    main(sys.argv[1:])

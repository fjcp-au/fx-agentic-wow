"""
Runs the build tool's candidate runs for FXMacroscope's harness (064538): the host half.

fx-macroharness runs this (declared in .microspace/services.toml) with the chain's uv Python (3.14), standard library
only, in the microspace's root, and restarts it when it dies. Every 60 s it asks the build tool's `tick` which
repos have a ready candidate, then, one repo at a time: plans (the tool takes the slot), writes request.json,
waits for the sandboxed runner (_candidate-runner.py) to write result.json, validates it as data, and reports
(the tool frees the slot and mails arch/coord-code). It moves no item and runs no code or git in candidates/.

Two folders, one writer each:
- <macrospace>/.macrospace/queues/candidates/REPO/  the host's: request.json, stop
- <macrospace>/.macrospace/candidates/REPO/         the runner's: result.json, heartbeat, the clone; read only here
"""

import errno
import json
import os
import re
import signal
import stat
import subprocess
import sys
import threading
import time

HERE             = os.path.dirname(os.path.abspath(__file__))
TICK_SECONDS     = 60
POLL_SECONDS     = 2
YIELD_SECONDS    = 30
STALE_SECONDS    = 300
GRACE_SECONDS    = 60
TOOL_TIMEOUT     = 120
RESULT_CAP       = 256 * 1024
HEARTBEAT_CAP    = 1024
BACKOFF_FIRST    = 300
BACKOFF_MAX      = 3600
NOTIFY_AFTER     = 3
DEFAULT_MINUTES  = 30
RESULTS          = ("passed", "failed", "main-failed", "flaky", "conflict", "broken", "stopped")
AGENT            = "2026-12-14-000000+0800-candidate-supervisor"   # the slot claim is keyed by MICA_AGENT
REPO_NAME        = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
READY_LINE       = re.compile(r"^candidate ready:\s*(\S+)\s*$", re.MULTILINE)

done = threading.Event()


def log(text):
    print(time.strftime("%Y-%m-%d %H:%M:%S%z"), text, flush=True)


def find_macrospace():
    path = os.getcwd()

    while True:
        if os.path.isdir(os.path.join(path, ".macrospace")):
            return path

        parent = os.path.dirname(path)

        if parent == path:
            raise RuntimeError("no .macrospace above " + os.getcwd())

        path = parent


def tool_script(microspace):
    for folder in (os.path.join(microspace, ".microspace", "safe-scripts"), os.path.expanduser("~/.config/fx-agents/safe-scripts"), HERE, os.path.join(HERE, os.pardir, os.pardir, "user", "safe-scripts")):
        path = os.path.normpath(os.path.join(folder, "build-queue.py"))

        if os.path.isfile(path):
            return path

    raise RuntimeError("no build-queue.py in the microspace's, the user's or the package's safe-scripts")


class Supervisor:
    def __init__(self):
        self.microspace = os.getcwd()
        self.macrospace = find_macrospace()
        self.python     = sys.executable
        self.script     = tool_script(self.microspace)
        self.host_dir   = os.path.join(self.macrospace, ".macrospace", "queues", "candidates")
        self.work_dir   = os.path.join(self.macrospace, ".macrospace", "candidates")
        self.failures   = {}   # repo -> consecutive runs that ended with no result of the runner's
        self.retry_at   = {}   # repo -> time before which it is not started again
        self.notified   = set()

        os.environ["MICA_MICROSPACE_ROOT"] = self.microspace
        os.environ["MICA_AGENT"]            = AGENT
        os.makedirs(self.host_dir, exist_ok=True)

    # ---- the tool

    def tool(self, command, repo=None, extra=()):
        # not -I: it drops the script's folder from sys.path, and build-queue imports its sibling modules;
        # -E and -s keep PYTHON* variables and the user site out (as macs's _build_slot.py runs it)
        argv = [self.python, "-E", "-s", self.script, "--command", command]

        if repo:
            argv += ["--repo", repo]

        argv += list(extra)

        try:
            result = subprocess.run(argv, capture_output=True, text=True, timeout=TOOL_TIMEOUT, cwd=self.microspace)
        except (OSError, subprocess.TimeoutExpired) as error:
            log("tool %s %s failed: %s" % (command, repo or "", error))
            return 1, ""

        if result.returncode != 0:
            log("tool %s %s refused (%d): %s" % (command, repo or "", result.returncode, (result.stdout + result.stderr).strip()[-300:]))

        return result.returncode, result.stdout

    # ---- reading what the runner wrote, as data only

    def read_runner_file(self, repo, name, cap):
        folder = os.path.join(self.work_dir, repo)

        try:
            dir_fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except FileNotFoundError:
            return None
        except OSError as error:
            if error.errno in (errno.ELOOP, errno.ENOTDIR):
                raise ValueError("%s is not a real folder" % repo)
            raise

        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=dir_fd)
        except FileNotFoundError:
            return None
        except OSError as error:
            if error.errno in (errno.ELOOP, errno.ENOTDIR):
                raise ValueError("%s/%s is a link" % (repo, name))
            raise
        finally:
            os.close(dir_fd)

        with os.fdopen(fd, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ValueError("%s/%s is not a regular file" % (repo, name))

            data = handle.read(cap + 1)

        if len(data) > cap:
            raise ValueError("%s/%s is over %d bytes" % (repo, name, cap))

        return data.decode("utf-8", "replace")

    def heartbeat(self, repo, request):
        """The heartbeat's time, or None when there is none, it is bad or it is for another request."""
        try:
            text = self.read_runner_file(repo, "heartbeat", HEARTBEAT_CAP)
        except (ValueError, OSError):
            return None

        if text is None:
            return None

        parts = text.split()

        try:
            return float(parts[1]) if len(parts) == 2 and parts[0] == request["id"] else None
        except ValueError:
            return None

    def runner_result(self, repo, request):
        """The validated result, None when the runner has not written one; raises ValueError when it is bad."""
        try:
            text = self.read_runner_file(repo, "result.json", RESULT_CAP)
        except OSError as error:
            raise ValueError("result.json unreadable: %s" % error)

        if text is None:
            return None

        try:
            raw = json.loads(text)
        except ValueError:
            raise ValueError("result.json is not JSON")

        if not isinstance(raw, dict):
            raise ValueError("result.json is not an object")

        if raw.get("id") != request["id"]:
            return None   # an earlier request's result

        if raw.get("result") not in RESULTS:
            raise ValueError("result.json has a bad result")

        items = set(entry["item"] for entry in request["entries"])

        merged = raw.get("merged", [])

        if not isinstance(merged, list) or not all(isinstance(each, str) and each in items for each in merged):
            raise ValueError("result.json merged names an item not in the request")

        failed = raw.get("failed")

        if failed is not None and failed not in items:
            raise ValueError("result.json failed names an item not in the request")

        conflicts = raw.get("conflicts", [])

        if not isinstance(conflicts, list):
            raise ValueError("result.json conflicts is not a list")

        clean = []

        for each in conflicts:
            if not isinstance(each, dict) or each.get("item") not in items:
                raise ValueError("result.json conflicts names an item not in the request")

            blockers = each.get("blockers", [])

            if not isinstance(blockers, list) or not all(isinstance(b, str) for b in blockers):
                raise ValueError("result.json blockers is bad")

            clean.append({"item": each["item"], "blockers": [b[:200] for b in blockers[:20]]})

        tail = raw.get("output", "")

        return {
            "id":        request["id"],
            "result":    raw["result"],
            "merged":    merged,
            "conflicts": clean,
            "failed":    failed,
            "output":    tail[-4000:] if isinstance(tail, str) else "",
        }

    # ---- one request

    def write_json(self, path, data):
        temp = path + ".tmp"

        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(data, handle)

        os.replace(temp, path)

    def folder(self, repo, create=False):
        path = os.path.join(self.host_dir, repo)

        if create:
            os.makedirs(path, exist_ok=True)

        return path

    def stopped(self, request, why):
        log("%s: stopped: %s" % (request.get("repo", "?"), why))
        return {"id": request["id"], "result": "stopped", "merged": [], "conflicts": [], "failed": None, "output": why, "synthetic": True}

    def touch(self, path):
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(time.strftime("%Y-%m-%d %H:%M:%S%z") + "\n")

    def watch(self, repo, request):
        """Wait for the runner's result, giving up by the heartbeat rule; returns the result to report."""
        stop_path  = os.path.join(self.folder(repo), "stop")
        started    = request["time"]
        next_yield = time.time() + YIELD_SECONDS
        stop_at    = None

        while not done.is_set():
            now = time.time()

            try:
                result = self.runner_result(repo, request)
            except ValueError as error:
                return self.stopped(request, "refused: %s" % error)

            if result is not None:
                return result

            beat = self.heartbeat(repo, request)
            last = beat if beat is not None else started

            if stop_at is None and (now - last > STALE_SECONDS or now > request["deadline"]):
                log("%s: giving up: %s" % (repo, "no heartbeat" if now - last > STALE_SECONDS else "past its minutes"))
                self.touch(stop_path)
                stop_at = now

            if stop_at is not None and now > min(stop_at, request["deadline"]) + GRACE_SECONDS:
                return self.stopped(request, "the runner did not answer")

            if stop_at is None and now >= next_yield:
                next_yield = now + YIELD_SECONDS
                code, out = self.tool("check", repo)

                if "yield" in out.split():
                    log("%s: asked to yield" % repo)
                    self.touch(stop_path)
                    stop_at = now

            done.wait(POLL_SECONDS)

        return None

    def finish(self, repo, request, result):
        """Report it (the tool reads and checks the runner's result itself, records, frees the slot, mails coord-code), then clear the request."""
        folder = self.folder(repo)
        code, out = self.tool("candidate-report", repo)

        # a refused report clears the request too, and counts as a failure: left behind it would be reported again and again
        for name in ("request.json", "stop"):
            try:
                os.remove(os.path.join(folder, name))
            except FileNotFoundError:
                pass

        if code != 0:
            log("%s: the report was refused; the request is cleared" % repo)
            out = ""

        # what the tool settled, not what the runner claimed: the tool checks the result itself
        match  = re.search(r"^candidate (\S+?):", out, re.MULTILINE)
        ended  = match.group(1) if match else result["result"]
        failed = code != 0 or result.get("synthetic") or ended == "broken" or (ended == "stopped" and result["result"] != "stopped")

        if failed:
            self.failures[repo] = self.failures.get(repo, 0) + 1
            delay = min(BACKOFF_FIRST * 2 ** (self.failures[repo] - 1), BACKOFF_MAX)
            self.retry_at[repo] = time.time() + delay
            log("%s: failure %d, next start in %d s" % (repo, self.failures[repo], delay))

            if self.failures[repo] >= NOTIFY_AFTER and repo not in self.notified:
                self.notified.add(repo)
                self.tool("candidate-notify", repo, ["--failures", str(self.failures[repo])])
        else:
            self.failures.pop(repo, None)
            self.retry_at.pop(repo, None)
            self.notified.discard(repo)

        log("%s: reported %s" % (repo, result["result"]))

    def load_request(self, repo):
        try:
            with open(os.path.join(self.folder(repo), "request.json"), encoding="utf-8") as handle:
                request = json.load(handle)
        except (OSError, ValueError):
            return None

        if not isinstance(request, dict) or not isinstance(request.get("id"), str) or not isinstance(request.get("entries"), list):
            return None

        request["repo"] = repo
        return request

    def resume(self):
        """A request left from before a restart: report its result, or `stopped` when its runner is gone."""
        for repo in sorted(os.listdir(self.host_dir)):
            # the tool keeps its own files here (waiting list, marks, holds, log, lock): only real folders are repos
            if not REPO_NAME.match(repo) or done.is_set() or not stat.S_ISDIR(os.lstat(os.path.join(self.host_dir, repo)).st_mode):
                continue

            request = self.load_request(repo)

            if request is None:
                continue

            log("%s: found request %s" % (repo, request["id"]))

            try:
                result = self.runner_result(repo, request)
            except ValueError as error:
                result = self.stopped(request, "refused: %s" % error)

            if result is None:
                beat = self.heartbeat(repo, request)
                last = beat if beat is not None else request.get("time", 0)

                if time.time() - last > STALE_SECONDS:
                    result = self.stopped(request, "no runner answered after a restart")
                else:
                    result = self.watch(repo, request)

            if result is not None:
                self.finish(repo, request, result)

    def start(self, repo):
        """True when a run was made (or its plan reported), "waiting" when the slot is not granted yet, False when the tool refused."""
        code, out = self.tool("candidate-plan", repo)

        if code != 0:
            return False

        now = time.time()

        try:
            plan = json.loads(out.strip().splitlines()[-1])

            if plan.get("state") == "waiting":
                log("%s: the slot is not granted yet" % repo)
                return "waiting"

            entries = [{"item": str(each["item"]), "branch": str(each["branch"])} for each in plan["entries"]]
            request = {
                "id":       "%s-%d" % (repo, int(now)),
                "repo":     repo,
                "main":     str(plan["main"]),
                "entries":  entries,
                "suite":    [str(each) for each in plan["suite"]],
                "time":     now,
                "deadline": now + 60 * int(plan.get("minutes", DEFAULT_MINUTES)),
            }
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
            # the plan holds the slot: report, so it is freed
            log("%s: the plan was unreadable (%s)" % (repo, error))
            bare = {"id": "none", "repo": repo, "entries": []}
            self.finish(repo, bare, self.stopped(bare, "the plan was unreadable"))
            return True

        folder = self.folder(repo, create=True)

        # a stop left by an earlier run whose report was refused would halt this one at once
        try:
            os.remove(os.path.join(folder, "stop"))
        except FileNotFoundError:
            pass

        self.write_json(os.path.join(folder, "request.json"), request)
        log("%s: request %s with %d branches" % (repo, request["id"], len(entries)))

        result = self.watch(repo, request)

        if result is not None:
            self.finish(repo, request, result)

        return True

    def loop(self):
        self.resume()

        while not done.is_set():
            code, out = self.tool("tick")

            for repo in READY_LINE.findall(out) if code == 0 else []:
                if done.is_set():
                    break

                if not REPO_NAME.match(repo) or time.time() < self.retry_at.get(repo, 0):
                    continue

                if self.start(repo):
                    break   # one repo at a time; a waiting claim stays with the repo that asked, since every claim is this one agent's

            done.wait(TICK_SECONDS)


def main():
    def stop(_signal, _frame):
        done.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    try:
        supervisor = Supervisor()
    except (OSError, RuntimeError) as error:
        log("cannot start: %s" % error)
        return 1

    log("candidate supervisor: macrospace %s, tool %s" % (supervisor.macrospace, supervisor.script))
    supervisor.loop()
    return 0


if __name__ == "__main__":
    sys.exit(main())

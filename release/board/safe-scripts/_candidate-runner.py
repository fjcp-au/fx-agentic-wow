"""
Runs the build tool's candidate runs inside the sandbox for FXMacroscope's harness (064538): the runner half.

fx-macroharness runs this (declared in .microspace/services.toml with sandboxed = true) under the microspace's
sandbox rules, which allow writes to <macrospace>/.macrospace/candidates/ only. It watches the supervisor's
.macrospace/queues/candidates/REPO/request.json and runs it with the build tool's _candidate_work.run_request
(clone, merge, suite, isolating a failure), writing heartbeat and result.json in .macrospace/candidates/REPO/.
A request is taken once: its id goes into heartbeat when taken, and a restarted runner skips it.
"""

import json
import re
import signal
import sys
import threading
import time

from pathlib import Path

WATCH_SECONDS = 2
REQUEST_CAP   = 256 * 1024
OUTPUT_CAP    = 4000
REPO_NAME     = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SHA           = re.compile(r"^[0-9a-f]{7,64}$")
TOOL_FOLDERS  = (".microspace/safe-scripts", "~/.config/fx-agents/safe-scripts", str(Path(__file__).resolve().parent))

done = threading.Event()


def log(text: str) -> None:
    print(time.strftime("%Y-%m-%d %H:%M:%S%z"), text, flush=True)


def find_macrospace() -> Path:
    here = Path.cwd()

    for path in (here, *here.parents):
        if (path / ".macrospace").is_dir():
            return path

    raise RuntimeError(f"no .macrospace above {here}")


def import_tool_modules() -> None:
    """
    Imports at start, while the sandbox still reads the release installed when this process began
    """
    global Waiting, run_request

    for folder in TOOL_FOLDERS:
        path = Path(folder).expanduser()

        if (path / "_candidate_work.py").is_file():
            sys.path.insert(0, str(path))
            from _candidate      import Waiting
            from _candidate_work import run_request
            return

    raise RuntimeError("no _candidate_work.py in the microspace's, the user's or the package's safe-scripts")


def write_atomic(path: Path, text: str) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def read_request(path: Path) -> dict | None:
    try:
        raw = path.read_bytes()[:REQUEST_CAP + 1]
        request = json.loads(raw.decode("utf-8")) if len(raw) <= REQUEST_CAP else None
        suite = request["suite"]

        valid = (
            isinstance(request["id"], str)
            and isinstance(request["main"], str) and SHA.match(request["main"])
            and isinstance(suite, list) and suite and all(isinstance(each, str) for each in suite)
            and all(isinstance(each["item"], str) and isinstance(each["branch"], str) for each in request["entries"])
        )

        request["deadline"] = float(request["deadline"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None

    return request if valid else None


def taken(folder: Path, request_id: str) -> bool:
    try:
        return (folder / "heartbeat").read_text(encoding="utf-8")[:1024].split()[:1] == [request_id]
    except OSError:
        return False


def outcome_json(request: dict, outcome) -> dict:
    merged = outcome.merged

    return {
        "id":        request["id"],
        "result":    outcome.result,
        "merged":    [each.item for each in merged.merged] if merged else [],
        "conflicts": [{"item": each.item, "blockers": merged.blockers.get(each.item, [])} for each in merged.conflicts] if merged else [],
        "failed":    outcome.failed.item if outcome.failed else None,
        "output":    outcome.output[-OUTPUT_CAP:],
    }


def run(macrospace: Path, repo: str, request: dict) -> None:
    host   = macrospace / ".macrospace" / "queues" / "candidates" / repo
    folder = macrospace / ".macrospace" / "candidates" / repo

    folder.mkdir(parents=True, exist_ok=True)

    def beat() -> None:
        write_atomic(folder / "heartbeat", f"{request['id']} {time.time()}\n")

    def halt() -> bool:
        return done.is_set() or (host / "stop").exists() or time.time() > request["deadline"]

    beat()

    entries = [Waiting(item=each["item"], repo=repo, branch=each["branch"], address="", added=0) for each in request["entries"]]

    try:
        result = outcome_json(request, run_request(macrospace / repo, entries, request["suite"], request["main"], halt, beat))
    except Exception as error:   # whatever happens, the supervisor gets an answer
        log(f"{repo}: failed: {error!r}")
        result = {"id": request["id"], "result": "broken", "merged": [], "conflicts": [], "failed": None, "output": f"the runner failed: {error!r}"}

    write_atomic(folder / "result.json", json.dumps(result))
    log(f"{repo}: {result['result']}")


def watch(macrospace: Path) -> None:
    host = macrospace / ".macrospace" / "queues" / "candidates"
    work = macrospace / ".macrospace" / "candidates"

    while not done.is_set():
        repos = sorted(path.name for path in host.iterdir()) if host.is_dir() else []

        for repo in repos:
            if done.is_set():
                break

            if not REPO_NAME.match(repo) or not (macrospace / repo / ".git").exists():
                continue

            request = read_request(host / repo / "request.json")

            if request and not taken(work / repo, request["id"]):
                log(f"{repo}: taking request {request['id']}")
                run(macrospace, repo, request)

        done.wait(WATCH_SECONDS)


def main() -> int:
    signal.signal(signal.SIGTERM, lambda *_: done.set())
    signal.signal(signal.SIGINT, lambda *_: done.set())

    try:
        macrospace = find_macrospace()
        import_tool_modules()
    except (RuntimeError, ImportError, OSError) as error:
        log(f"cannot start: {error}")
        return 1

    log(f"candidate runner: macrospace {macrospace}")
    watch(macrospace)
    return 0


if __name__ == "__main__":
    sys.exit(main())

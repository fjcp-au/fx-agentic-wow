# ---
# description: "repair the iOS simulator's lost shared library cache (host op, unsandboxed; takes no arguments): shuts down every simulator (xcrun simctl shutdown all), rebuilds the cache (xcrun simctl runtime dyld_shared_cache update --all --force), then test-boots one available iPhone simulator of the newest iOS runtime, waits for it to finish booting, checks twice, 10 seconds apart, that the same SpringBoard process is running, and shuts it down again; stops at the first failure. Use when simulators crash on boot with SpringBoard crash dialogs (Library not loaded, Foundation), e.g. after macOS purged /Library/Developer/CoreSimulator/Caches/dyld/ on a near-full disk. Interrupts every running simulator"
#
# args: []
#
# when:        simulators crash on boot, with SpringBoard crashes or a missing Foundation
# timeout:     2400
# stdout:      each step as it runs, then 'OK' with the simulator that booted cleanly
# ---

import json
import subprocess
import sys
import time

from typing import NoReturn


type Seconds = int

SHUTDOWN_TIMEOUT:   Seconds = 60
LIST_TIMEOUT:       Seconds = 60
BOOT_TIMEOUT:       Seconds = 60
REBUILD_TIMEOUT:    Seconds = 1200
BOOTSTATUS_TIMEOUT: Seconds = 240
SPAWN_TIMEOUT:      Seconds = 30
SAMPLE_GAP:         Seconds = 10
# worst case: shutdown + rebuild + list + boot + bootstatus + 2 samples and the gap + the final shutdown = 1750, under the front matter's 2400


def main() -> int:
    step("shut down every simulator", "shutdown", "all", timeout=SHUTDOWN_TIMEOUT)
    step("rebuild the shared library cache", "runtime", "dyld_shared_cache", "update", "--all", "--force", timeout=REBUILD_TIMEOUT)
    say(f"OK: {test_boot()} booted cleanly, SpringBoard running")
    return 0


def say(text: str) -> None:
    print(text, flush=True)


def fail(text: str) -> NoReturn:
    print(f"ERROR: {text}", file=sys.stderr)
    raise SystemExit(1)


def simctl(*args: str, timeout: Seconds) -> subprocess.CompletedProcess[str]:
    cmd = ["xcrun", "simctl", *args]

    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        fail(f"{' '.join(cmd)} did not finish within {timeout} seconds")
    except OSError as e:
        fail(f"cannot run {' '.join(cmd)}: {e}")


def step(label: str, *args: str, timeout: Seconds) -> str:
    say(f"==> {label}")
    done = simctl(*args, timeout=timeout)

    if done.returncode != 0:
        fail(f"{label} failed (exit {done.returncode}): {(done.stderr or done.stdout).strip()}")

    return done.stdout


def test_boot() -> str:
    udid, name = pick_device()
    step(f"boot {name}", "boot", udid, timeout=BOOT_TIMEOUT)

    try:
        step("wait for the boot to finish", "bootstatus", udid, "-b", timeout=BOOTSTATUS_TIMEOUT)
        check_springboard(udid)
    finally:
        stopped = simctl("shutdown", udid, timeout=SHUTDOWN_TIMEOUT)

        if stopped.returncode != 0:
            print(f"ERROR: the test simulator did not shut down (exit {stopped.returncode}): {stopped.stderr.strip()}", file=sys.stderr)
            raise SystemExit(1)

    return name


def pick_device() -> tuple[str, str]:
    listing = json.loads(step("list the available simulators", "list", "devices", "available", "--json", timeout=LIST_TIMEOUT))

    for runtime, devices in sorted(listing.get("devices", {}).items(), reverse=True):
        if "iOS" not in runtime:
            continue

        for device in devices:
            if device.get("isAvailable", True) and "iPhone" in device.get("name", ""):
                return device["udid"], f"{device['name']} ({runtime.rsplit('.', 1)[-1]})"

    fail("no available iPhone simulator to test-boot")


def check_springboard(udid: str) -> None:
    say("==> check SpringBoard stays up")
    first = springboard_pid(udid)
    time.sleep(SAMPLE_GAP)
    second = springboard_pid(udid)

    if first is None or first != second:
        fail(f"SpringBoard is not staying up (pids {first}, {second}): the cache is still bad")


def springboard_pid(udid: str) -> str | None:
    done = simctl("spawn", udid, "launchctl", "list", timeout=SPAWN_TIMEOUT)

    if done.returncode != 0:
        fail(f"cannot list the test simulator's processes (exit {done.returncode}): {done.stderr.strip()}")

    rows = (line.split("\t") for line in done.stdout.splitlines())

    return next((row[0].strip() for row in rows if len(row) == 3 and row[2].strip() == "com.apple.SpringBoard" and row[0].strip().isdigit()), None)


if __name__ == "__main__":
    sys.exit(main())

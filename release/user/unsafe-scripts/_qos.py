"""
The macOS priority builds and test runs start under, so FXMacroscope and voice dictation keep the cores
(120327: `taskpolicy -c LEVEL CMD`; the children of CMD inherit the level; it lowers priority only and grants no access).
"""

# provisional until the measurement in the macs repo picks the level: `utility` shares every core at a lower priority, `background` runs on the efficiency cores only
LEVEL = "utility"

PREFIX = ["/usr/sbin/taskpolicy", "-c", LEVEL]

# the commands a build or test run is made of: only these start under the prefix
HEAVY = ("cargo", "swift", "xcodebuild")


def under_prefix(command: list[str]) -> list[str]:
    """
    The command with the priority prefix in front when it is a build or test command, else unchanged; there is no fallback: a rerun without the prefix could run a failed build twice
    """
    return [*PREFIX, *command] if command and command[0] in HEAVY else command

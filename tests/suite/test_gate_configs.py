"""
The shared release-gate, given each repo's .microspace/release-gate.toml, does what that repo's own release-gate.py did

tests/gate_configs/<repo>/cases.json records, for each repo, scenarios (the changed files, the tag, the arguments) and the cargo commands
its own script ran for them, taken from the scripts before they were retired; the shared script must run the same commands. `--workspace` and a
`-p` for every package are the same selection, and so are the flags of an llvm-cov run in any order, so both are normalised.
"""

import json
import re
import subprocess
import sys
import tomllib

from pathlib import Path
from typing  import Any

import pytest

from _qos    import PREFIX
from conftest import RunScript


GATE_CONFIGS = Path(__file__).parent / "gate_configs"
REPOS        = sorted(path.name for path in GATE_CONFIGS.iterdir() if path.is_dir())
DEFAULTS     = {
    "mode": "quick", "filter": "", "min_lines": 0, "tag": "v1.0.0", "diff_fails": False, "metadata_fails": False,
    "working": [], "committed": [], "untracked": [],
    "bump": [0, '--- a/Cargo.toml\n+++ b/Cargo.toml\n@@ -1 +1 @@\n-version = "1.0.0"\n+version = "1.0.1"\n'],
}


def cases() -> list[Any]:
    return [
        pytest.param(repo, case, id=f"{repo}-{index}")
        for repo in REPOS
        for index, case in enumerate(json.loads((GATE_CONFIGS / repo / "cases.json").read_text(encoding="utf-8"))["cases"])
    ]


def normal(commands: list[list[str]], names: set[str]) -> list[list[str]]:
    out = []

    for command in commands:
        if command[:3] == ["cargo", "llvm-cov", "nextest"]:
            out.append(sorted(command))
            continue

        if "-E" in command and sorted(re.findall(r"rdeps\(=[^)]*\)", command[command.index("-E") + 1])) == sorted(f"rdeps(={name})" for name in names):
            command = [part for i, part in enumerate(command) if part != "-E" and command[i - 1] != "-E"] + ["--workspace"]

        packages = {command[i + 1] for i, part in enumerate(command) if part == "-p"}
        rest     = [part for i, part in enumerate(command) if part != "-p" and not (i and command[i - 1] == "-p") and part != "--workspace"]
        wide     = "--workspace" in command or packages >= names
        out.append([*rest, "ALL" if wide else ",".join(sorted(packages)) or "-"])

    return out


def reply(command: list[str], scenario: dict[str, Any], metadata: str) -> tuple[int, str]:
    if command[:2] == ["git", "describe"]:
        return (0, scenario["tag"] + "\n") if scenario["tag"] else (128, "fatal: no tag\n")

    if command[:3] == ["git", "diff", "--name-only"]:
        if scenario["diff_fails"]:
            return 128, "fatal\n"

        match command[-1]:
            case last if last.endswith("..HEAD"): files = scenario["committed"]
            case "HEAD":                           files = scenario["working"]
            case _:                                files = [*scenario["committed"], *scenario["working"]]

        return 0, "".join(f"{file}\n" for file in sorted(set(files)))

    if command[:3] == ["git", "ls-files", "--others"]:
        return 0, "".join(f"{file}\n" for file in scenario["untracked"])

    if command[:3] == ["git", "diff", "-U0"]:
        return scenario["bump"][0], scenario["bump"][1]

    if command[:2] == ["cargo", "metadata"]:
        return (101, "error\n") if scenario["metadata_fails"] else (0, metadata)

    return 0, "     Summary [   0.018s] 1 test run: 1 passed, 0 skipped\n"


@pytest.mark.parametrize(("repo", "case"), cases())
def test_the_shared_gate_runs_what_the_repos_own_gate_ran(repo: str, case: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript) -> None:
    recorded = json.loads((GATE_CONFIGS / repo / "cases.json").read_text(encoding="utf-8"))
    config   = (GATE_CONFIGS / repo / "release-gate.toml").read_text(encoding="utf-8")
    scenario = {**DEFAULTS, **case["scenario"]}
    root     = tmp_path / "a" / "b" / repo
    metadata = json.dumps({
        "workspace_root": str(root),
        "packages":       [{"name": p["name"], "manifest_path": str(root / p["manifest"]), "dependencies": [{"name": d} for d in p["dependencies"]]} for p in recorded["packages"]],
    })
    commands: list[list[str]] = []

    def fake(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        command = [str(part) for part in command]
        command = command[len(PREFIX):] if command[:len(PREFIX)] == PREFIX else command
        commands.append(command)
        code, out = reply(command, scenario, metadata)

        if kwargs.get("capture_output") or kwargs.get("stdout") == subprocess.PIPE:
            return subprocess.CompletedProcess(command, code, stdout=out, stderr="")

        (kwargs.get("stdout") or sys.stdout).write(out)
        return subprocess.CompletedProcess(command, code)

    (root / ".microspace").mkdir(parents=True)
    (root / ".microspace" / "release-gate.toml").write_text(config, encoding="utf-8")

    for path in [*tomllib.loads(config).get("require", []), *(entry["manifest"] for entry in tomllib.loads(config).get("build-first", []))]:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text("[package]\n", encoding="utf-8")

    monkeypatch.setattr(subprocess, "run", fake)
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(root))
    monkeypatch.chdir(tmp_path)

    flags = {"mode": scenario["mode"], **({"filter": scenario["filter"]} if scenario["filter"] else {}), **({"min-lines": str(scenario["min_lines"])} if scenario["min_lines"] else {})}
    code  = run_script("release-gate", **flags)
    names = {package["name"] for package in recorded["packages"]}

    prefix = str(root.resolve()) + "/"
    ran    = [[part.removeprefix(prefix) for part in c] for c in commands if c[0] != "git" and c[:2] != ["cargo", "metadata"]]

    assert normal(ran, names) == case["expected"]
    assert (code == 0) is case["passes"]

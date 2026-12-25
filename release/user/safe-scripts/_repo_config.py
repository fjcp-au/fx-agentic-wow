"""
Load and check a repo's .microspace/<name>.toml, the per-repo facts for the shared release-gate and install-binaries scripts
"""

import tomllib

from collections.abc import Callable
from pathlib         import Path
from typing          import Any


type Rule = Callable[[Any], Any]

REQUIRED = object()


def load_config(root: Path, name: str, rules: dict[str, tuple[Rule, Any]]) -> dict[str, Any]:
    """
    The checked values of the config file, a default for each key it leaves out; a missing or wrong file is a plain message, not a traceback
    """
    path = root / ".microspace" / f"{name}.toml"
    data = _parse(path, name)

    if unknown := sorted(set(data) - set(rules)):
        raise SystemExit(f"ERROR: {path} has keys {name} doesn't know: {', '.join(unknown)}; it knows {', '.join(rules)}")

    return {key: _value(path, key, rule, default, data) for key, (rule, default) in rules.items()}


def _parse(path: Path, name: str) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"ERROR: {path} is missing; {name} reads this repo's facts from it") from None
    except OSError as error:
        raise SystemExit(f"ERROR: {path} can't be read: {error}") from None
    except tomllib.TOMLDecodeError as error:
        raise SystemExit(f"ERROR: {path} is not valid TOML: {error}") from None


def _value(path: Path, key: str, rule: Rule, default: Any, data: dict[str, Any]) -> Any:
    if key not in data:
        if default is REQUIRED:
            raise SystemExit(f"ERROR: {path} needs {key}")

        return default

    try:
        return rule(data[key])
    except ValueError as error:
        raise SystemExit(f"ERROR: {path}: {key} {error}") from None


def boolean(value: Any) -> bool:
    if not isinstance(value, bool):
        raise ValueError("must be true or false")

    return value


def percentage(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        raise ValueError("must be a whole number from 0 to 100")

    return value


def text(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("must be a non-empty string")

    return value


def texts(value: Any) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(each, str) and each for each in value):
        raise ValueError("must be a list of non-empty strings")

    return value


def file_names(value: Any) -> list[str]:
    """
    Plain file names only: nothing that could reach outside the directory they are joined onto
    """
    names = texts(value)

    if bad := next((name for name in names if "/" in name or "\\" in name or name in (".", "..")), None):
        raise ValueError(f"must be plain file names, with no / and not . or .., not {bad!r}")

    return names


def one_of(*choices: str) -> Rule:
    def rule(value: Any) -> str:
        if value not in choices:
            raise ValueError(f"must be one of {', '.join(choices)}")

        return value

    return rule

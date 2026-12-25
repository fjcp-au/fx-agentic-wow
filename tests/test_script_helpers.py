"""
Every shipped script finds the helper modules it imports: in its own folder, or in the user's safe-scripts when it adds that folder to its path
"""

import ast

from pathlib import Path

import pytest


RELEASE = Path(__file__).resolve().parent.parent / "release"
SHARED  = RELEASE / "user" / "safe-scripts"


def scripts() -> list[Path]:
    return sorted(
        path
        for folder in RELEASE.rglob("*-scripts")
        if folder.is_dir() and "tools" not in folder.parts
        for path in folder.glob("*.py")
    )


def helpers_imported(path: Path) -> set[str]:
    tree  = ast.parse(path.read_text(encoding="utf-8"))
    names = set()

    for node in ast.walk(tree):
        match node:
            case ast.Import():
                names |= {alias.name.split(".")[0] for alias in node.names}
            case ast.ImportFrom() if node.level == 0 and node.module:
                names.add(node.module.split(".")[0])

    return {name for name in names if name.startswith("_") and not name.startswith("__")}


def reaches_shared(path: Path) -> bool:
    """
    Whether the script puts the user's safe-scripts on its path (the board's candidate runner reads them from there too)
    """
    source = path.read_text(encoding="utf-8")
    return "board" in path.parts and path.parent.name == "safe-scripts" or ("sys.path.insert" in source and '"safe-scripts"' in source)


def name(path: Path) -> str:
    return path.relative_to(RELEASE).as_posix()


@pytest.mark.parametrize("path", scripts(), ids=name)
def test_every_imported_helper_is_shipped_where_the_script_finds_it(path: Path) -> None:
    folders = [path.parent, *([SHARED] if reaches_shared(path) else [])]
    missing = sorted(helper for helper in helpers_imported(path) if not any((folder / f"{helper}.py").is_file() for folder in folders))

    assert not missing, f"{name(path)} imports {missing}, which no folder it reads ships"

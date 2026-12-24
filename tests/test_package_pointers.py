"""
No shipped document points at a place the package doesn't ship: a private repo's file, or a link or install path that goes nowhere
"""

import re

from pathlib import Path

import pytest


RELEASE   = Path(__file__).resolve().parent.parent / "release"
PACKAGE   = "/opt/homebrew/share/fx-agentic-wow"
LINK      = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
INSTALLED = re.compile(re.escape(PACKAGE) + r"/([A-Za-z0-9_./-]+[A-Za-z0-9_])")
PRIVATE   = re.compile(r"fx-agents-wow/docs|\.microspace/skills/|\$\(macrospace\)/fx-agents-arch|\.\./fx-agents-arch|\.\./\.microspace/")

# The design describes the old places on purpose
TELLS_HISTORY = {"docs/wow-design.md"}

# Links into the home microspace's own docs (its designs, logs, queues and backlog), and examples in a copied skill
HOME_DOCS = re.compile(r"(^|/)(designs|logs|queues|plans|analyses|product-backlog)/|design-philosophy\.md|maximising-throughput\.md|layering-principles\.md|^\$/|^docs/design\.md$|NAME")


def documents() -> list[Path]:
    return sorted(path for path in RELEASE.rglob("*.md") if path.is_file())


def name(path: Path) -> str:
    return path.relative_to(RELEASE).as_posix()


@pytest.mark.parametrize("path", documents(), ids=name)
def test_no_pointer_to_a_private_place(path: Path) -> None:
    if name(path) in TELLS_HISTORY:
        pytest.skip("describes the old places")
    found = PRIVATE.findall(path.read_text(encoding="utf-8"))
    assert not found, f"{name(path)} points at a place the package doesn't ship: {sorted(set(found))}"


@pytest.mark.parametrize("path", documents(), ids=name)
def test_every_link_and_install_path_exists(path: Path) -> None:
    text    = path.read_text(encoding="utf-8")
    links   = [target for target in LINK.findall(text) if target.endswith(".md") and ":" not in target and not HOME_DOCS.search(target)]
    missing = [target for target in links if not (path.parent / target).exists()]
    missing += [f"{PACKAGE}/{rest}" for rest in INSTALLED.findall(text) if not (RELEASE / rest).exists()]
    assert not missing, f"{name(path)} points at what the package doesn't ship: {missing}"

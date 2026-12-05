"""Dependencies point inward: interfaces -> application -> domain."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).parent.parent / "src" / "tetris"

FORBIDDEN = {
    "domain": ("tetris.application", "tetris.interfaces", "tetris.agent", "pygame", "torch",
               "numpy"),
    "application": ("tetris.interfaces", "tetris.agent", "pygame", "torch"),
    "agent/domain": ("tetris.application", "tetris.interfaces", "tetris.agent.application",
                     "tetris.agent.infrastructure", "pygame", "torch"),
    "agent/application": ("tetris.interfaces", "tetris.agent.infrastructure", "pygame", "torch"),
    "agent/infrastructure": ("tetris.interfaces", "pygame"),
}


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


@pytest.mark.parametrize("layer", sorted(FORBIDDEN))
def test_inner_layers_do_not_depend_on_outer_layers_or_frameworks(layer):
    files = list((SRC / layer).rglob("*.py"))
    assert files
    violations = [
        f"{path.relative_to(SRC)} imports {module}"
        for path in files
        for module in imported_modules(path)
        if module.startswith(FORBIDDEN[layer])
    ]
    assert violations == []

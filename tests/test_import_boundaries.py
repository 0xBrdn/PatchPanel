import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "patchpanel"
SOURCES = sorted(path.relative_to(PACKAGE) for path in PACKAGE.rglob("*.py"))


@pytest.mark.parametrize("path", SOURCES, ids=str)
def test_import_boundaries(path: Path) -> None:
    layer = path.parts[0]
    network_modules = {"socket", "asyncio", "http", "ssl", "websockets", "aiohttp"}
    forbidden = {"pygame", "subprocess"}
    if layer != "bridge":
        forbidden |= network_modules

    tree = ast.parse((PACKAGE / path).read_text(encoding="utf-8"), filename=str(path))
    os_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
            os_names.update(alias.asname or "os" for alias in node.names if alias.name == "os")
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            modules = [node.module or ""]
            if node.module == "os":
                for alias in node.names:
                    assert alias.name not in {"system", "*"}, f"{path}:{node.lineno} imports os.{alias.name}"
        else:
            continue

        for module in modules:
            assert module.partition(".")[0] not in forbidden, f"{path}:{node.lineno} imports {module}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "system" and isinstance(node.value, ast.Name):
            assert node.value.id not in os_names, f"{path}:{node.lineno} uses os.system"

import ast
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "backend" / "app"

# O motor só pode usar a si mesmo e a biblioteca padrão que não acessa disco nem rede.
ENGINE_ALLOWED = {
    "__future__",
    "abc",
    "collections",
    "dataclasses",
    "enum",
    "fractions",
    "functools",
    "itertools",
    "math",
    "operator",
    "random",
    "re",
    "types",
    "typing",
}


def imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            found.add("." * node.level + (node.module or ""))
    return found


def forbidden_engine_imports(path: Path) -> set[str]:
    return {
        name
        for name in imports(path)
        if not (name == "app.rules_engine" or name.startswith("app.rules_engine."))
        and name.split(".")[0] not in ENGINE_ALLOWED
    }


def test_rules_engine_is_isolated():
    files = list((APP / "rules_engine").rglob("*.py"))
    assert files
    assert {str(path): bad for path in files if (bad := forbidden_engine_imports(path))} == {}


@pytest.mark.parametrize(
    "line", ["import sqlalchemy", "from app.models import Campanha", "from app.ai import x"]
)
def test_isolation_check_detects_violations(tmp_path, line):
    path = tmp_path / "regra.py"
    path.write_text(line)
    assert forbidden_engine_imports(path)


@pytest.mark.skipif(shutil.which("git") is None, reason="git não instalado")
@pytest.mark.parametrize(
    ("path", "ignored"),
    [
        ("LIVRO DO JOGADOR.pdf", True),
        ("knowledge/extracted/phb.json", True),
        ("data/database/campanhas.db", True),
        ("backend/campanhas.db-wal", True),
        (".env", True),
        (".env.example", False),
        ("backend/app/main.py", False),
    ],
)
def test_private_files_are_ignored_by_git(path, ignored):
    if not (ROOT / ".git").exists():
        pytest.skip("cópia sem repositório git")
    result = subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=ROOT)
    assert (result.returncode == 0) is ignored

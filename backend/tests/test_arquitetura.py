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
    "contextlib",
    "copy",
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
    "unicodedata",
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


def test_app_does_not_use_the_importer():
    """O PyMuPDF e a leitura dos PDFs ficam só no programa de importação."""
    for path in APP.rglob("*.py"):
        roots = {name.split(".")[0] for name in imports(path)}
        assert not roots & {"ingestion", "pymupdf", "fitz"}, path


def test_only_one_module_knows_pymupdf():
    users = [
        p.name for p in (ROOT / "backend" / "ingestion").rglob("*.py") if "pymupdf" in imports(p)
    ]
    assert users == ["pdf.py"]


@pytest.mark.skipif(shutil.which("git") is None, reason="git não instalado")
@pytest.mark.parametrize(
    ("path", "ignored"),
    [
        ("LIVRO DO JOGADOR.pdf", True),
        ("knowledge/extracted/phb.json", True),
        ("data/database/campanhas.db", True),
        ("data/database/conhecimento.db", True),
        ("data/paginas/phb/010.jpg", True),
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

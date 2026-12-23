"""Monta o aplicativo para Windows com o Python dentro: python scripts/empacotar.py

Precisa da interface compilada (npm run build) e de internet. Funciona em qualquer sistema,
porque só baixa e copia arquivos. O resultado fica em dist/.
"""

import hashlib
import io
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
NAME = "DnD Master Assistant"
FOLDER = DIST / NAME
RUNTIME = FOLDER / "runtime"
PACKAGES = RUNTIME / "Lib" / "site-packages"

# Python oficial para Windows, publicado pela Python Software Foundation no NuGet.
PYTHON_VERSION = "3.13.17"
PYTHON_URL = (
    f"https://api.nuget.org/v3-flatcontainer/python/{PYTHON_VERSION}/python.{PYTHON_VERSION}.nupkg"
)
PYTHON_SHA256 = "dce409744b088f94c6e37ba41f8100c384c27e029e843237364c602d30d475e5"
# O PyMuPDF usa esta biblioteca da Microsoft, que falta em um Windows recém-instalado.
MSVC = "msvc-runtime==14.51.36231"
MSVC_DLL = "msvcp140.dll"
SOURCES = ("backend/app", "backend/ingestion", "backend/migrations", "backend/alembic.ini")
# Partes do Python que o aplicativo não usa.
UNUSED = ("tkinter", "idlelib", "test", "turtledemo", "ensurepip", "site-packages/pip")
SHORTCUTS = ("iniciar.bat", "importar_livros.bat", "abrir_pasta_dos_dados.bat", ".env.example")
PIP = (sys.executable, "-m", "pip", "--disable-pip-version-check")
WINDOWS = (
    "--platform", "win_amd64", "--python-version", PYTHON_VERSION.rsplit(".", 1)[0],
    "--implementation", "cp", "--only-binary=:all:",
)  # fmt: skip


def add_python() -> None:
    with urllib.request.urlopen(PYTHON_URL) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != PYTHON_SHA256:
        raise SystemExit("O Python baixado não é o esperado.")
    with zipfile.ZipFile(io.BytesIO(content)) as package:
        for item in package.infolist():
            inside = item.filename.removeprefix("tools/")
            if inside == item.filename or item.is_dir():
                continue
            if inside.lower().removeprefix("lib/").startswith(tuple(f"{part}/" for part in UNUSED)):
                continue
            target = RUNTIME / inside
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(package.read(item))


def add_packages() -> None:
    requirements = ROOT / "backend" / "requirements.txt"
    subprocess.run(
        [*PIP, "install", "--quiet", "--no-compile", "--target", str(PACKAGES), *WINDOWS,
         "-r", str(requirements)],
        check=True,
    )  # fmt: skip
    # Atalhos de linha de comando, que apontam para o computador que montou o pacote.
    shutil.rmtree(PACKAGES / "bin", ignore_errors=True)
    downloads = DIST / "downloads"
    subprocess.run(
        [*PIP, "download", "--quiet", "--no-deps", "--dest", str(downloads), *WINDOWS, MSVC],
        check=True,
    )
    with zipfile.ZipFile(next(downloads.glob("msvc_runtime-*.whl"))) as wheel:
        inside = next(name for name in wheel.namelist() if name.endswith(f"data/{MSVC_DLL}"))
        (RUNTIME / MSVC_DLL).write_bytes(wheel.read(inside))


def add_app() -> None:
    ignore = shutil.ignore_patterns("__pycache__")
    for name in SOURCES:
        source, target = ROOT / name, FOLDER / name
        if source.is_dir():
            shutil.copytree(source, target, ignore=ignore)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    shutil.copytree(ROOT / "frontend" / "dist", FOLDER / "frontend" / "dist")
    for name in SHORTCUTS:
        text = (ROOT / name).read_text(encoding="utf-8")
        # O cmd do Windows se perde em desvios quando as linhas não terminam em CRLF.
        (FOLDER / name).write_text(text, encoding="utf-8", newline="\r\n")


def version() -> str:
    text = (ROOT / "backend/app/__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__ = "(.+)"', text)[1]


def main() -> None:
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise SystemExit("Compile a interface antes: em frontend/, npm run build")
    if FOLDER.exists():
        shutil.rmtree(FOLDER)
    print("1/4 Baixando o Python...")
    add_python()
    print("2/4 Baixando as bibliotecas...")
    add_packages()
    print("3/4 Copiando o aplicativo...")
    add_app()
    print("4/4 Compactando...")
    archive = shutil.make_archive(
        str(DIST / f"DnD-Master-Assistant-{version()}-windows"), "zip", DIST, NAME
    )
    print(f"\nPronto: {archive}")


if __name__ == "__main__":
    main()

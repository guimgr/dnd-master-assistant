"""Prepara o aplicativo: ambiente Python, dependências e interface compilada."""

import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = BACKEND / ".venv"
MIN_PYTHON = (3, 12)
MIN_NODE = (22, 12)


def run(*command: str | Path, cwd: Path) -> None:
    subprocess.run([str(part) for part in command], cwd=cwd, check=True)


def check_requirements() -> str:
    if sys.version_info < MIN_PYTHON:
        raise SystemExit("Instale o Python 3.12 ou mais novo: https://www.python.org/downloads/")
    node, npm = shutil.which("node"), shutil.which("npm")
    message = "Instale o Node.js 22.12 ou mais novo: https://nodejs.org/"
    if node is None or npm is None:
        raise SystemExit(message)
    output = subprocess.run([node, "--version"], capture_output=True, text=True, check=True).stdout
    match = re.match(r"v(\d+)\.(\d+)", output)
    if match is None or (int(match[1]), int(match[2])) < MIN_NODE:
        raise SystemExit(message)
    return npm


def main() -> None:
    npm = check_requirements()
    dev = "--dev" in sys.argv

    print("1/3 Preparando o Python...")
    python = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not python.exists():
        venv.create(VENV, with_pip=True)
    requirements = "requirements-dev.txt" if dev else "requirements.txt"
    run(
        python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
        "-r", requirements, cwd=BACKEND,
    )  # fmt: skip

    print("2/3 Baixando os componentes da interface...")
    run(npm, "ci", "--no-audit", "--no-fund", "--loglevel=error", cwd=FRONTEND)

    print("3/3 Compilando a interface...")
    run(npm, "run", "build", cwd=FRONTEND)
    print("\nPronto. Para abrir o aplicativo, execute iniciar.bat")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"\nA instalação parou em: {' '.join(error.cmd)}") from error

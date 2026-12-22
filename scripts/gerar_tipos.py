"""Gera os tipos do frontend a partir da API. Execute após mudar rotas ou esquemas."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.main import create_app  # noqa: E402

TYPES = ROOT / "frontend" / "src" / "types"


def main() -> None:
    schema = TYPES / "openapi.json"
    content = json.dumps(create_app().openapi(), ensure_ascii=False, indent=2) + "\n"
    schema.write_text(content, encoding="utf-8", newline="\n")
    npx = shutil.which("npx")
    if npx is None:
        raise SystemExit("Node.js não encontrado.")
    # Fora do package.json porque ainda não aceita TypeScript 7 como dependência.
    subprocess.run(
        [npx, "--yes", "openapi-typescript@7.13.0", str(schema), "-o", str(TYPES / "openapi.ts")],
        check=True,
    )


if __name__ == "__main__":
    main()

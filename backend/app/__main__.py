"""Inicia o aplicativo: python -m app [--sem-navegador | --abrir-pasta]"""

import json
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import uvicorn

from app.core.config import get_settings
from app.main import create_app


def _is_running(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/situacao", timeout=1) as response:
            return json.load(response).get("aplicativo") == "dnd-master-assistant"
    except (OSError, ValueError, urllib.error.URLError):
        return False


def _open_when_ready(url: str) -> None:
    for _ in range(60):
        if _is_running(url):
            webbrowser.open(url)
            return
        time.sleep(0.5)


def main() -> int:
    settings = get_settings()
    url = f"http://127.0.0.1:{settings.port}"
    if "--abrir-pasta" in sys.argv:
        settings.create_directories()
        print(f"Os dados ficam em {settings.books_dir.parent}")
        if sys.platform == "win32":
            os.startfile(settings.books_dir.parent)
        return 0
    open_browser = "--sem-navegador" not in sys.argv

    if _is_running(url):
        print(f"O aplicativo já está aberto em {url}")
        if open_browser:
            webbrowser.open(url)
        return 0
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", settings.port)) == 0:
            print(f"A porta {settings.port} está em uso. Defina DND_PORT no arquivo .env.")
            return 1

    if open_browser:
        threading.Thread(target=_open_when_ready, args=(url,), daemon=True).start()
    print(f"Abrindo em {url}. Feche esta janela para encerrar.")
    uvicorn.run(create_app(settings), host="127.0.0.1", port=settings.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

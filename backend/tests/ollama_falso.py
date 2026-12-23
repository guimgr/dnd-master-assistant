"""Servidor que fala como o Ollama, com respostas combinadas pelo teste."""

import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


class OllamaFalso:
    def __init__(self, url: str) -> None:
        self.url = url
        self.modelos = ["qwen3.5:2b-q4_K_M"]
        self.resposta = ["Não ", "sei."]
        self.erro: str | None = None
        self.pedidos: list[tuple[str, dict]] = []

    def lines(self, path: str, body: dict) -> list[dict]:
        if path == "/api/chat":
            if body["model"] not in self.modelos:
                return [{"error": f"model '{body['model']}' not found"}]
            parts = [{"message": {"content": part}} for part in self.resposta]
            return [*parts, {"error": self.erro} if self.erro else {"done": True}]
        if path == "/api/pull":
            self.modelos.append(body["model"])
            return [
                {"status": "pulling manifest"},
                {"digest": "a", "total": 100, "completed": 40},
                {"digest": "b", "total": 10},
                {"digest": "a", "total": 100, "completed": 100},
                {"status": "success"},
            ]
        return [{"done": True}]


@contextmanager
def serve():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/api/version":
                self._send([{"version": "0.99.0"}])
            else:
                models = [{"name": name, "size": 5} for name in fake.modelos]
                self._send([{"models": models}])

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            fake.pedidos.append((self.path, body))
            lines = fake.lines(self.path, body)
            self._send(lines, 404 if len(lines) == 1 and "error" in lines[0] else 200)

        def _send(self, lines, status=200):
            self.send_response(status)
            self.end_headers()
            for line in lines:
                self.wfile.write(json.dumps(line).encode() + b"\n")

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    fake = OllamaFalso(f"http://127.0.0.1:{server.server_port}")
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield fake
    finally:
        server.shutdown()
        server.server_close()

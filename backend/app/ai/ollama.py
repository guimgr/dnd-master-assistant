"""Fala com o Ollama instalado neste computador. Nada sai para a internet."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException, HTTPResponse
from typing import Any
from urllib.parse import urlsplit

from app.ai.fornecedor import IndisponivelError, ModeloInstalado, Pedido
from app.core.errors import AppError, ConflictError

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
CONNECT_TIMEOUT = 3
# Em um PC sem placa de vídeo, ler os trechos antes da primeira palavra pode levar minutos.
ANSWER_TIMEOUT = 600
# Tempo que o modelo fica na memória depois da última pergunta.
KEEP_LOADED = "5m"


class Ollama:
    def __init__(self, url: str) -> None:
        address = urlsplit(url)
        if address.scheme != "http" or address.hostname not in LOCAL_HOSTS:
            raise ValueError(
                "O Ollama precisa estar neste computador, como http://127.0.0.1:11434."
            )
        self._host = address.hostname
        self._port = address.port or 11434
        self._answers = 0

    def versao(self) -> str:
        return self._json("GET", "/api/version")["version"]

    def modelos(self) -> list[ModeloInstalado]:
        return [
            ModeloInstalado(nome=item["name"], tamanho_bytes=item["size"])
            for item in self._json("GET", "/api/tags")["models"]
        ]

    def gerar(self, pedido: Pedido) -> Iterator[str]:
        for part in self._stream("/api/chat", self._chat(pedido)):
            if content := part.get("message", {}).get("content"):
                yield content

    def gerar_estruturado(self, pedido: Pedido, formato: dict[str, Any]) -> dict[str, Any]:
        content = "".join(
            part.get("message", {}).get("content", "")
            for part in self._stream("/api/chat", {**self._chat(pedido), "format": formato})
        )
        try:
            answer = json.loads(content)
        except ValueError as error:
            raise ConflictError("O modelo não terminou a resposta. Tente de novo.") from error
        if not isinstance(answer, dict):
            raise ConflictError("O modelo respondeu em um formato inesperado. Tente de novo.")
        return answer

    def baixar(self, modelo: str) -> Iterator[tuple[int, int]]:
        """Devolve quanto já chegou e o total, em bytes, somando os arquivos do modelo."""
        files: dict[str, tuple[int, int]] = {}
        for part in self._stream("/api/pull", {"model": modelo}):
            if part.get("digest") and part.get("total"):
                files[part["digest"]] = (part.get("completed", 0), part["total"])
                done, total = zip(*files.values(), strict=True)
                yield sum(done), sum(total)

    def liberar(self, modelo: str) -> None:
        self._json("POST", "/api/generate", {"model": modelo, "keep_alive": 0, "stream": False})

    # Apoio

    def _chat(self, pedido: Pedido) -> dict[str, Any]:
        self._answers += 1
        # O Ollama guarda cada pergunta na memória, cerca de 200 MB por vez no modelo de 4B, até
        # 8 GB. Descarregar depois da resposta devolve esse espaço; carregar de novo leva segundos.
        renew = self._answers >= pedido.renovar
        if renew:
            self._answers = 0
        return {
            "model": pedido.modelo,
            "messages": [
                {"role": "system", "content": pedido.instrucoes},
                {"role": "user", "content": pedido.mensagem},
            ],
            # Pensar antes de responder multiplica o tempo em computadores comuns.
            "think": False,
            "keep_alive": 0 if renew else KEEP_LOADED,
            "options": {
                "num_ctx": pedido.contexto,
                "num_predict": pedido.maximo,
                "temperature": pedido.temperatura,
            },
        }

    def _json(self, method: str, path: str, body: dict | None = None) -> dict[str, Any]:
        with self._request(method, path, body, CONNECT_TIMEOUT * 5) as response:
            return json.loads(response.read())

    def _stream(self, path: str, body: dict) -> Iterator[dict[str, Any]]:
        with self._request("POST", path, body, ANSWER_TIMEOUT) as response:
            while line := response.readline():
                part = json.loads(line)
                if part.get("error"):
                    raise _failure(part["error"])
                yield part

    @contextmanager
    def _request(
        self, method: str, path: str, body: dict | None, timeout: int
    ) -> Iterator[HTTPResponse]:
        # Conexão direta: o proxy configurado no sistema não vale para este computador.
        connection = HTTPConnection(self._host, self._port, timeout=CONNECT_TIMEOUT)
        try:
            connection.connect()
            connection.sock.settimeout(timeout)
            payload = None if body is None else json.dumps(body)
            connection.request(method, path, payload, {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise _failure(_message(response.read()))
            yield response
        except TimeoutError as error:
            raise IndisponivelError("O Ollama demorou demais para responder.") from error
        except (OSError, HTTPException, ValueError) as error:
            raise IndisponivelError("O Ollama não está respondendo. Abra o Ollama.") from error
        finally:
            # Fechar no meio da resposta faz o Ollama parar de gerar.
            connection.close()


def _message(content: bytes) -> str:
    try:
        return str(json.loads(content)["error"])
    except (ValueError, KeyError, TypeError):
        return ""


def _failure(message: str) -> AppError:
    lowered = message.lower()
    if "not found" in lowered:
        return ConflictError("O modelo escolhido ainda não foi baixado.")
    if "memory" in lowered:
        return ConflictError(
            "Faltou memória para este modelo. Feche outros programas ou escolha um mais leve."
        )
    return ConflictError(f"O Ollama não conseguiu concluir: {message or 'erro sem descrição'}")

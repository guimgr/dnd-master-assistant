"""O que o aplicativo pede a um modelo de linguagem, seja qual for o programa que o executa."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Protocol

from app.core.errors import AppError


class IndisponivelError(AppError):
    """O programa que executa os modelos não respondeu."""

    status_code = 503


@dataclass(frozen=True)
class Pedido:
    modelo: str
    instrucoes: str
    mensagem: str
    # Tamanho do contexto e da resposta, em tokens. Contexto maior ocupa mais memória.
    contexto: int
    maximo: int
    temperatura: float = 0.0
    # Depois de tantas respostas o modelo sai da memória e volta limpo.
    renovar: int = 5


@dataclass(frozen=True)
class ModeloInstalado:
    nome: str
    tamanho_bytes: int


class Fornecedor(Protocol):
    def versao(self) -> str: ...

    def modelos(self) -> list[ModeloInstalado]: ...

    def gerar(self, pedido: Pedido) -> Iterator[str]: ...

    def gerar_estruturado(self, pedido: Pedido, formato: dict[str, Any]) -> dict[str, Any]: ...

    def baixar(self, modelo: str) -> Iterator[tuple[int, int]]: ...

    def liberar(self, modelo: str) -> None: ...

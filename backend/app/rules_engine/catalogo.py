"""O que o motor recebe dos livros. Quem chama lê o banco e entrega estes objetos prontos."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from app.rules_engine.base import Ref, normalizar


@dataclass(frozen=True)
class Registro:
    chave: str
    nome: str
    categoria: str
    ref: Ref
    dados: Mapping[str, Any]
    # Título da tabela e linhas, na ordem do livro.
    tabelas: Mapping[str, list[list[str]]] = field(default_factory=dict)
    # Texto corrido, só para registros em que o motor precisa dele.
    texto: str = ""
    # Página impressa de cada característica, quando ela tem título próprio no livro.
    paginas: Mapping[str, int] = field(default_factory=dict)
    # A pessoa marcou o registro como errado na Biblioteca.
    rejeitado: bool = False


def _singular(nome: str) -> str:
    return " ".join(palavra.removesuffix("s") for palavra in normalizar(nome).split())


class Catalogo:
    def __init__(self, registros: Iterable[Registro]) -> None:
        self._por_chave = {item.chave: item for item in registros}
        self._por_nome = {
            (item.categoria, normalizar(item.nome)): item for item in self._por_chave.values()
        }

        self._no_singular = {
            (item.categoria, _singular(item.nome)): item for item in self._por_chave.values()
        }

    def abrir(self, chave: str | None, categoria: str) -> Registro | None:
        registro = self._por_chave.get(chave or "")
        return registro if registro and registro.categoria == categoria else None

    def por_nome(self, categoria: str, nome: str) -> Registro | None:
        """Aceita diferença de plural: o livro escreve "2 Adagas" e "Passos Sem Rastro"."""
        exato = self._por_nome.get((categoria, normalizar(nome)))
        return exato or self._no_singular.get((categoria, _singular(nome)))

    def listar(self, categoria: str) -> list[Registro]:
        itens = [item for item in self._por_chave.values() if item.categoria == categoria]
        return sorted(itens, key=lambda item: normalizar(item.nome))

    def nome(self, chave: str) -> str:
        registro = self._por_chave.get(chave)
        return registro.nome if registro else chave

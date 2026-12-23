"""Os trechos dos livros em memória, prontos para a busca."""

from collections import Counter
from collections.abc import Iterable
from threading import Lock

from app.ai.lexico import LexicalIndex
from app.ai.trechos import Trecho, read_passages
from app.core.knowledge import KnowledgeDatabase

CANDIDATES = 60
# Uma seção longa não pode ocupar sozinha todos os lugares da resposta.
PER_SOURCE = 3


class Acervo:
    def __init__(self, passages: Iterable[Trecho]) -> None:
        # Uma tabela que está no registro e na seção da classe entra uma vez só.
        unique = {(item.livro, item.pagina, item.texto): item for item in reversed([*passages])}
        self.trechos = [*reversed(unique.values())]
        self._index = LexicalIndex(self.trechos)

    def search(self, question: str, limit: int, livro: str | None = None) -> list[Trecho]:
        allowed = None
        if livro is not None:
            allowed = {i for i, item in enumerate(self.trechos) if item.livro == livro}
        found = self._index.search(question, CANDIDATES, allowed)
        used: Counter[tuple[str, str]] = Counter()
        chosen = []
        for item in (self.trechos[index] for index in found):
            source = (item.tipo, item.referencia)
            used[source] += 1
            if used[source] <= PER_SOURCE:
                chosen.append(item)
        return chosen[:limit]


class AcervoLoader:
    """Monta o acervo na primeira pergunta e de novo só quando os livros são reimportados."""

    def __init__(self, knowledge: KnowledgeDatabase) -> None:
        self._knowledge = knowledge
        self._lock = Lock()
        self._stamp: float | None = None
        self._acervo = Acervo([])

    def load(self) -> Acervo:
        with self._lock, self._knowledge.session() as books:
            stamp = self._knowledge.path.stat().st_mtime
            if stamp != self._stamp:
                self._acervo = Acervo(read_passages(books))
                self._stamp = stamp
            return self._acervo

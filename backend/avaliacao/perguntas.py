import re
from dataclasses import dataclass
from pathlib import Path

from app.services.busca import normalize

FOLDER = Path(__file__).parent


@dataclass(frozen=True)
class Pergunta:
    livro: str
    paginas: frozenset[int]
    # Expressão que precisa estar no trecho certo, sem acentos e em minúsculas.
    resposta: re.Pattern[str]
    texto: str

    def answered_by(self, livro: str, pagina: int, content: str) -> bool:
        return livro == self.livro and pagina in self.paginas and self.states(content)

    def states(self, content: str) -> bool:
        return self.resposta.search(normalize(content)) is not None


def answerable() -> list[Pergunta]:
    questions = []
    for line in (FOLDER / "perguntas.tsv").read_text(encoding="utf-8").splitlines():
        livro, pages, answer, content = line.split("\t")
        numbers = frozenset(int(page) for page in pages.split(","))
        questions.append(Pergunta(livro, numbers, re.compile(answer), content))
    return questions


def unanswerable() -> list[str]:
    return (FOLDER / "sem_resposta.txt").read_text(encoding="utf-8").splitlines()

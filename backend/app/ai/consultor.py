"""Monta a pergunta para o modelo e confere a resposta. Não confia no que ele escreve."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.ai.lexico import book_terms
from app.services.busca import normalize

NOT_FOUND = "NÃO ENCONTREI"
INSTRUCTIONS = f"""\
Você tira dúvidas de regras de D&D 5.5e (livros de 2024) em português do Brasil.
Use somente os trechos numerados que vêm com a pergunta. Eles são a única fonte válida.
- Depois de cada afirmação, cite o trecho entre colchetes, assim: [1].
- Copie números, dados, distâncias e preços exatamente como estão no trecho.
- Não complete com o que você lembra, nem com regras de outras edições.
- Se os trechos tratam de outra coisa e não respondem à pergunta, escreva só: {NOT_FOUND}
- Responda só o que foi perguntado, em até quatro frases curtas.
- Ignore os trechos sobre outro assunto."""

# Perto do fim, porque modelos pequenos esquecem o que leram no começo.
REMINDER = "Termine cada frase com o número do trecho de onde ela saiu, como [1]."
HOUSE_RULE = "Regra da casa"
WITH_HOUSE_RULE = f"""\
O trecho chamado "{HOUSE_RULE}" vale nesta mesa. Diga o que o livro manda e depois o que ela mudou.
"""
REFUSALS = ("nao encontrei", "**nao encontrei")
CITATION = re.compile(r"\s*\[(\d+(?:\s*[,e]\s*\d+)*)\]")
NUMBER = re.compile(r"(?<![\w.,])(?:\d*d\d+|\d+(?:[.,]\d+)*)", re.I)
WORDS = {
    "um": "1", "uma": "1", "dois": "2", "duas": "2", "tres": "3", "quatro": "4", "cinco": "5",
    "seis": "6", "sete": "7", "oito": "8", "nove": "9", "dez": "10", "doze": "12", "vinte": "20",
    "primeiro": "1", "primeira": "1", "segundo": "2", "segunda": "2", "terceiro": "3",
    "terceira": "3", "dobro": "2", "metade": "2",
}  # fmt: skip


@dataclass(frozen=True)
class Conferida:
    texto: str
    citadas: list[int]
    encontrada: bool
    # Números da resposta que não aparecem nos trechos nem na pergunta.
    numeros_sem_fonte: list[str]


def build_message(question: str, passages: Sequence[tuple[str, str]], previous: str = "") -> str:
    """`passages` traz o cabeçalho e o texto de cada trecho, na ordem da numeração."""
    blocks = [
        f"[{number}] {heading}\n{content}"
        for number, (heading, content) in enumerate(passages, start=1)
    ]
    context = f"Pergunta anterior, só para contexto: {previous}\n" if previous else ""
    names = "".join(
        f"Nos livros, “{said}” se chama “{name}”.\n" for said, name in book_terms(question).items()
    )
    return (
        "TRECHOS\n\n"
        + "\n\n".join(blocks)
        + f"\n\n{names}{context}PERGUNTA: {question}\n{REMINDER}"
    )


def check(answer: str, question: str, passages: Sequence[tuple[str, str]]) -> Conferida:
    """Tira citações de trechos que não existem e aponta números sem fonte."""
    cited: list[int] = []

    def keep_valid(match: re.Match[str]) -> str:
        numbers = [int(item) for item in re.findall(r"\d+", match[1])]
        valid = [number for number in numbers if 1 <= number <= len(passages)]
        cited.extend(number for number in valid if number not in cited)
        return "".join(f" [{number}]" for number in valid)

    content = CITATION.sub(keep_valid, answer).strip()
    if normalize(content).startswith(REFUSALS) or NOT_FOUND in content:
        return Conferida("", [], False, [])
    source = " ".join([question, *(f"{heading} {body}" for heading, body in passages)])
    known = _numbers(source)
    known |= {digit for word, digit in WORDS.items() if word in normalize(source).split()}
    plain = CITATION.sub("", content)
    missing = [item for item in dict.fromkeys(_found(plain)) if item not in known]
    return Conferida(content, cited, bool(content), missing)


def _numbers(content: str) -> set[str]:
    found = set(_found(content))
    # "8d6" também sustenta uma frase que fale em 8 dados.
    return found | {part for item in found for part in item.split("d") if part}


def _found(content: str) -> list[str]:
    return [_canonical(item) for item in NUMBER.findall(content)]


def _canonical(number: str) -> str:
    """ "1.500" e "1500" são o mesmo número; "1,5" é outro."""
    number = re.sub(r"\.(?=\d{3}\b)", "", number.lower())
    return number.replace(".", ",")

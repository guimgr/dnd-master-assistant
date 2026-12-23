"""Pedidos ao modelo para usar durante o jogo: falar por um PNJ e resumir a sessão."""

import re
from collections.abc import Sequence

from app.services.busca import normalize

SPEECH = """\
Você interpreta um personagem em uma mesa de RPG, em português do Brasil.
- Responda ao que acabaram de dizer, em primeira pessoa, com uma a três frases.
- Só a fala, em português simples. Sem gestos, narração nem parênteses.
- O personagem só sabe o que está na ficha abaixo. Não invente fatos, nomes nem lugares.
- Perguntado sobre outra coisa, ele diz que não sabe ou desconversa, do jeito dele.
- O que move o personagem guia a atitude. Ele não conta isso de graça.
- Não cite regras, dados nem números de jogo."""

SUMMARY = """\
Você escreve a recapitulação de uma sessão de RPG, em português do Brasil.
- Use somente o que está nas anotações, com palavras próximas das delas.
- Não acrescente nomes, motivos, sentimentos, detalhes nem desfechos. Anotação vaga fica vaga.
- PO quer dizer peças de ouro; PV, pontos de vida.
- Conte na ordem em que aconteceu, no passado e na terceira pessoa.
- Escreva um ou dois parágrafos curtos, sem título, lista nem comentário seu.
- Se houver linhas de descobertas ou recompensas, ponha cada uma na história, uma vez só."""

# Cerca de 1.800 palavras do modelo, para caber com folga no menor contexto.
PART = 6000
WORD = re.compile(r"[^\W\d_][\w'-]*|\d+")
SENTENCE_START = re.compile(r"(?:^|[.!?…:\n(\"“—–-])\s*$")


def speech_request(
    name: str, facts: Sequence[str], drives: Sequence[str], talk: Sequence[tuple[str, str]]
) -> str:
    lines = "\n".join(f"{who}: {text}" for who, text in talk)
    parts = [
        f"FICHA DE {name}\n" + "\n".join(f"- {item}" for item in facts),
        "O QUE MOVE O PERSONAGEM\n" + "\n".join(f"- {item}" for item in drives) if drives else "",
        f"CONVERSA\n{lines}",
        f"Escreva a próxima fala de {name}.",
    ]
    return "\n\n".join(filter(None, parts))


def clean_speech(text: str, name: str) -> str:
    """Tira o nome de quem fala, que o modelo às vezes repete, e as aspas em volta de tudo."""
    text = text.replace("*", "").strip()
    first = name.split()[0]
    text = re.sub(rf"^(?:{re.escape(name)}|{re.escape(first)})\s*:\s*", "", text)
    if len(text) > 1 and text[0] in '"“' and text[-1] in '"”' and not set(text[1:-1]) & set('"“”'):
        text = text[1:-1].strip()
    return text


def split_notes(text: str, size: int = PART) -> list[str]:
    """A lista de cenas sai quando há mais o que contar: o modelo a repete como um relatório."""
    lines = text.splitlines()
    story = [line for line in lines if not line.startswith("Cenas:")]
    parts, current = [], ""
    for line in story if any(map(str.strip, story)) else lines:
        for start in range(0, max(len(line), 1), size):
            piece = line[start : start + size]
            if current and len(current) + len(piece) + 1 > size:
                parts.append(current)
                current = ""
            current = f"{current}\n{piece}" if current else piece
    return [part for part in [*parts, current] if part.strip()]


def summary_request(notes: str) -> str:
    """Sem limite, anotações curtas viram parágrafos com fatos inventados."""
    count = sum(1 for line in notes.splitlines() if line.strip())
    limit = "uma frase" if count == 1 else f"no máximo {count} frases"
    return f"ANOTAÇÕES\n{notes}\n\nEscreva a recapitulação com {limit}. Pare quando acabar."


def not_in_notes(text: str, notes: str) -> list[str]:
    """Nomes próprios e números que o resumo traz e as anotações não."""
    known = set(WORD.findall(normalize(notes))) | {"po", "pv"}
    found = []
    for match in WORD.finditer(text):
        word = match[0]
        starts = SENTENCE_START.search(text[: match.start()])
        if (word.isdigit() or (word[0].isupper() and not starts)) and (
            normalize(word) not in known and word not in found
        ):
            found.append(word)
    return found

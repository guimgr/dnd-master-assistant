"""Transforma o que a pessoa digita em uma consulta FTS5."""

import re
import unicodedata

STOP_WORDS = frozenset(
    "a ao aos as com como da das de do dos e é em na nas no nos o os ou para pela pelo por que "
    "se um uma qual quais funciona funcionam".split()
)
# Do mais específico para o mais geral. O que sobra é buscado como início de palavra.
ENDINGS = (
    "ando", "endo", "indo", "ados", "adas", "idos", "idas", "ado", "ada", "ido", "ida",
    "oes", "aes", "ais", "eis", "ao", "al", "el", "as", "os", "es", "ar", "er", "ir",
    "s", "a", "o", "e",
)  # fmt: skip
# A tradução do Livro do Jogador usa "Imobilizado" onde os outros livros usam "Agarrado".
SYNONYMS = {"agarr": "imobiliz", "imobiliz": "agarr"}
MIN_STEM = 4


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    letters = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(letters.lower().split())


def terms(query: str) -> list[str]:
    words = re.findall(r"\w+", query.lower())
    useful = [word for word in words if word not in STOP_WORDS]
    return [normalize(word) for word in (useful or words)]


def stem(word: str) -> str:
    """Reduz plural e gênero, para que "condições" encontre "condição"."""
    for ending in ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= MIN_STEM:
            return word[: -len(ending)]
    return word


def match_expression(query: str, *, every_word: bool = True) -> str | None:
    """Consulta segura: cada termo vai entre aspas, sem operadores vindos do usuário."""
    parts = [_alternatives(stem(term)) for term in terms(query)]
    return (" AND " if every_word else " OR ").join(parts) or None


def _alternatives(word: str) -> str:
    options = [word, *([SYNONYMS[word]] if word in SYNONYMS else [])]
    return "(" + " OR ".join(f'"{option}"*' for option in options) + ")"

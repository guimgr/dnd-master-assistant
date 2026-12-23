"""Busca por palavras feita para perguntas inteiras. Funciona sem modelo de IA."""

import math
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from difflib import get_close_matches
from functools import lru_cache

from app.ai.trechos import Trecho
from app.services.busca import STOP_WORDS, normalize
from app.services.busca import stem as reduce_word

WORD = re.compile(r"\w+")
# Palavras que aparecem na pergunta, mas não dizem qual é o assunto.
QUESTION_WORDS = frozenset(
    """
    acontece acontecem alguem algum alguma ate cada caso coisa consegue consigo da dar deve devo
    dizer diferenca ela ele entao esta estou eu exatamente existe existem explica explique fala
    faz fazer faco fazem leva levar lugar sofre
    fica foi funciona ganha ganho ha isso ja lhe livro me mesmo meu meus
    minha minhas muito nao nesse onde pode podem posso preciso precisa quais qual qualquer quando
    quanta quantas quanto quantos quem quer quero regra regras sao ser serve seu seus sobre sou
    sua suas tem tenho ter tipo tudo uso usa usar uma vai vale voce mim
    """.split()
)
# Nomes que a mesa usa e o nome que está nos livros importados. Valem tanto quanto a palavra dita.
SAME_THING = {
    "agarrar": "imobilizar", "agarro": "imobilizar", "agarrado": "imobilizado",
    "meia cobertura": "cobertura parcial", "halfling": "pequenino", "tiefling": "tiferino",
    "ranger": "guardião", "patrulheiro": "guardião", "warlock": "bruxo", "sorcerer": "feiticeiro",
    "wizard": "mago", "rogue": "ladino", "fighter": "guerreiro", "monk": "monge",
    "cleric": "clérigo", "druid": "druida", "raça": "espécie", "raças": "espécies",
    "reviver": "revivificar", "penumbra": "meia-luz", "hp": "pontos de vida",
    "pv": "pontos de vida", "slot": "espaço de magia", "slots": "espaços de magia",
    "cair de": "queda", "cai de": "queda", "caiu de": "queda", "caem de": "queda",
    "xp": "pontos de experiência", "míssil mágico": "mísseis mágicos",
}  # fmt: skip
# Pistas do assunto, com peso menor que a palavra dita.
JARGON = {
    "ca": "classe armadura", "cd": "classe dificuldade",
    "rolar": "jogar jogada", "rolo": "jogar jogada", "rolagem": "jogada", "tirar": "jogar",
    "critico": "acerto critico", "crita": "acerto critico", "critar": "acerto critico",
    "falhas": "fracasso", "falha": "fracasso", "vida": "pontos vida", "morrer": "morte",
    "morrendo": "morte salvaguarda", "morre": "morte", "cair": "queda",
    "caiu": "queda inconsciente", "cai": "queda", "custa": "custo preco", "preco": "custo",
    "valor": "preco", "comprar": "custo", "compra": "custo", "loja": "equipamento custo",
    "spell": "magia", "feitico": "magia", "turno": "rodada", "talentos": "talento",
    "estalagem": "hospedagem", "taverna": "hospedagem", "noite": "hospedagem dia",
    "cavalo": "montaria", "agua": "subaquatico", "forte": "forca", "dormir": "descanso longo",
    "furtivo": "furtividade", "esconder": "furtividade", "luz": "iluminar",
    "peso": "carga capacidade", "carregar": "carga capacidade", "teste": "salvaguarda",
    "save": "salvaguarda", "resistir": "salvaguarda", "ressuscitar": "revivificar reviver",
    "curar": "cura", "envenenado": "veneno", "colado": "corpo", "dificil": "dificuldade",
    "tesouro": "covil", "grupo": "personagens", "monstro": "criatura", "monstros": "criaturas",
    "ficar": "condicao", "voar": "voo", "antecedencia": "antecedente", "pericia": "proficiencia",
}  # fmt: skip
JARGON_WEIGHT = 0.35
TITLE_WEIGHT, PATH_WEIGHT = 3.0, 0.7
SATURATION, LENGTH_EFFECT = 1.2, 0.5
PLURAL = re.compile(r"(oes|aes)$")
# Semelhança para aceitar uma palavra que não está nos livros, como "contramágica".
SPELLING = 0.8
# Vale quando o título inteiro está na pergunta, como "Bola de Fogo".
TITLE_BONUS = 0.6


@lru_cache(maxsize=60_000)
def stem(word: str) -> str:
    # "Anões" e "anão" são curtos demais para a redução comum.
    return reduce_word(PLURAL.sub("ao", word))


def stems(content: str) -> list[str]:
    return [stem(word) for word in WORD.findall(normalize(content)) if word not in STOP_WORDS]


def book_terms(question: str) -> dict[str, str]:
    """Termos da pergunta que os livros chamam por outro nome."""
    asked = f" {' '.join(WORD.findall(normalize(question)))} "
    return {said: name for said, name in SAME_THING.items() if f" {normalize(said)} " in asked}


def query_weights(question: str) -> dict[str, float]:
    question = " ".join([question, *book_terms(question).values()])
    words = [word for word in WORD.findall(normalize(question)) if word not in STOP_WORDS]
    useful = [word for word in words if word not in QUESTION_WORDS] or words
    weights = {stem(word): 1.0 for word in useful}
    for word in words:
        for extra in stems(JARGON.get(word, "")):
            weights.setdefault(extra, JARGON_WEIGHT)
    return weights


class LexicalIndex:
    """BM25 com peso maior para o título do trecho."""

    def __init__(self, passages: Sequence[Trecho]) -> None:
        self._postings: dict[str, list[tuple[int, float]]] = defaultdict(list)
        self._titles: list[frozenset[str]] = []
        lengths = []
        for index, passage in enumerate(passages):
            title = stems(passage.titulo)
            counts: Counter[str] = Counter()
            for weight, words in (
                (TITLE_WEIGHT, title),
                (PATH_WEIGHT, stems(passage.caminho)),
                (1.0, stems(passage.texto)),
            ):
                for word in words:
                    counts[word] += weight
            for word, count in counts.items():
                self._postings[word].append((index, count))
            self._titles.append(frozenset(title))
            lengths.append(sum(counts.values()))
        average = sum(lengths) / len(lengths) if lengths else 1.0
        self._norms = [1 - LENGTH_EFFECT + LENGTH_EFFECT * size / average for size in lengths]

    def search(self, question: str, limit: int, allowed: set[int] | None = None) -> list[int]:
        weights = self._known(query_weights(question))
        scores: dict[int, float] = defaultdict(float)
        total = len(self._titles)
        rarity = {}
        for word, weight in weights.items():
            found = self._postings.get(word, [])
            rarity[word] = math.log(1 + (total - len(found) + 0.5) / (len(found) + 0.5))
            for index, count in found:
                gain = count * (SATURATION + 1) / (count + SATURATION * self._norms[index])
                scores[index] += weight * rarity[word] * gain
        for index in scores:
            title = self._titles[index]
            if title and all(word in weights for word in title):
                scores[index] += TITLE_BONUS * sum(weights[w] * rarity[w] for w in title)
        chosen: Iterable[int] = scores if allowed is None else scores.keys() & allowed
        return sorted(chosen, key=lambda index: (-scores[index], index))[:limit]

    def _known(self, weights: dict[str, float]) -> dict[str, float]:
        """Troca a palavra que nenhum livro usa pela mais parecida, se houver."""
        known: dict[str, float] = {}
        for word, weight in weights.items():
            if word not in self._postings and len(word) > 4:
                word = next(iter(get_close_matches(word, self._postings, 1, SPELLING)), word)
            known[word] = max(weight, known.get(word, 0.0))
        return known

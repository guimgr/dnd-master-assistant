"""Uso, em backend/: python -m avaliacao [--perfil leve] [--modelo nome] [--quantas 30]

Sem --perfil, mede só a busca, que não usa IA.
"""

import argparse
import time

from app.ai.acervo import Acervo, AcervoLoader
from app.ai.consultor import INSTRUCTIONS, build_message, check
from app.ai.fornecedor import Pedido
from app.ai.ollama import Ollama
from app.ai.perfis import POR_ID, Perfil
from app.core.config import get_settings
from app.core.knowledge import KnowledgeDatabase
from avaliacao.perguntas import Pergunta, answerable, unanswerable

TOP = 5


def main() -> None:
    parser = argparse.ArgumentParser(description="Mede a busca e o consultor de regras.")
    parser.add_argument("--perfil", choices=[key for key, item in POR_ID.items() if item.modelo])
    parser.add_argument("--modelo", help="usa outro modelo com os limites do perfil")
    parser.add_argument("--quantas", type=int, help="usa só parte das perguntas")
    options = parser.parse_args()
    settings = get_settings()
    acervo = AcervoLoader(KnowledgeDatabase(settings.knowledge_path)).load()
    questions = answerable()
    measure_search(acervo, questions)
    if options.perfil:
        step = max(1, len(questions) // options.quantas) if options.quantas else 1
        profile = POR_ID[options.perfil]
        model = options.modelo or profile.modelo
        measure_answers(acervo, questions[::step], Ollama(settings.ollama_url), profile, model)


def measure_search(acervo: Acervo, questions: list[Pergunta]) -> float:
    found = 0
    for question in questions:
        passages = acervo.search(question.texto, TOP)
        if any(_answers(question, item) for item in passages):
            found += 1
        else:
            print(f"  não achou: {question.texto}")
    print(f"Busca: {found} de {len(questions)} com o trecho certo entre os {TOP} primeiros.")
    return found / len(questions)


def measure_answers(
    acervo: Acervo, questions: list[Pergunta], provider: Ollama, profile: Perfil, model: str
) -> None:
    right = cited = doubtful = 0
    seconds = []
    for question in questions:
        passages = acervo.search(question.texto, profile.trechos)
        result, elapsed = _ask(provider, profile, model, question.texto, passages)
        seconds.append(elapsed)
        good = question.states(result.texto)
        source = any(_answers(question, passages[number - 1]) for number in result.citadas)
        right += good
        cited += source
        doubtful += bool(result.numeros_sem_fonte)
        if not (good and source):
            print(f"  {question.texto}\n    {result.texto or 'não encontrei'}", flush=True)
    refused = 0
    invented = unanswerable()[:: 1 if len(questions) > 50 else 2]
    for text in invented:
        passages = acervo.search(text, profile.trechos)
        result, elapsed = _ask(provider, profile, model, text, passages)
        refused += not result.encontrada
        if result.encontrada:
            print(f"  inventou: {text}\n    {result.texto}")
    total = len(questions)
    print(f"Modelo {model}, perfil {profile.nome}")
    print(f"  resposta com o dado certo: {right} de {total}")
    print(f"  citou o trecho certo: {cited} de {total}")
    print(f"  com número sem fonte: {doubtful} de {total}")
    print(f"  disse que não encontrou: {refused} de {len(invented)} sem resposta nos livros")
    print(f"  tempo por resposta: {sum(seconds) / total:.1f} s")


def _ask(provider, profile, model, question, passages):
    sources = [
        (f"{p.caminho} › {p.titulo} ({p.livro_titulo}, p. {p.pagina})", p.texto) for p in passages
    ]
    request = Pedido(
        modelo=model,
        instrucoes=INSTRUCTIONS,
        mensagem=build_message(question, sources),
        contexto=profile.contexto,
        maximo=profile.maximo,
    )
    start = time.perf_counter()
    answer = "".join(provider.gerar(request))
    return check(answer, question, sources), time.perf_counter() - start


def _answers(question: Pergunta, item) -> bool:
    return question.answered_by(item.livro, item.pagina, f"{item.titulo} {item.texto}")


if __name__ == "__main__":
    main()

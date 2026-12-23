import json

import pytest
from fastapi.testclient import TestClient

from app.ai import trechos
from app.ai.acervo import AcervoLoader
from app.ai.computador import Computador, read_computer
from app.ai.consultor import check
from app.ai.lexico import LexicalIndex, query_weights
from app.ai.ollama import Ollama
from app.ai.perfis import POR_ID, recommend
from app.api import dependencies
from app.core.config import ROOT
from app.core.knowledge import KnowledgeDatabase
from app.main import create_app
from avaliacao.__main__ import measure_search
from avaliacao.perguntas import answerable
from ingestion.gravacao import save
from tests.livro_ficticio import SPELL, build_book
from tests.ollama_falso import serve

URL = "/api/assistente"
BOOKS = ROOT / "data" / "database" / "conhecimento.db"


@pytest.fixture
def ollama():
    with serve() as fake:
        yield fake


@pytest.fixture
def client(settings, ollama, monkeypatch):
    monkeypatch.setattr(dependencies, "read_computer", lambda: Computador(8, 0, ""))
    save(build_book(), "abc", settings.knowledge_path)
    app = create_app(settings.model_copy(update={"ollama_url": ollama.url}))
    with TestClient(app, base_url="http://127.0.0.1") as test_client:
        yield test_client


def ask(client, pergunta, **data):
    response = client.post(f"{URL}/perguntar", json={"pergunta": pergunta, **data})
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines()]


# Trechos e busca


def test_split_keeps_every_word_and_repeats_table_heading():
    table = "Preços\nItem | Custo\n" + "\n".join(f"Pato {n} | {n} PO" for n in range(200))
    chunks = trechos.split(f"Começo.\n\n{table}\n\nFim.", 300)
    assert max(map(len, chunks)) <= 300
    assert all(chunk.startswith("Preços\nItem | Custo") for chunk in chunks[2:-1])
    assert {f"Pato {n} | {n} PO" for n in range(200)} <= set("\n".join(chunks).split("\n"))
    assert chunks[0].startswith("Começo.") and chunks[-1].endswith("Fim.")


def test_long_paragraph_is_cut_between_sentences():
    text = " ".join(f"O pato número {n} atravessa a estrada." for n in range(60))
    chunks = trechos.split(text, 200)
    assert all(chunk.endswith(".") for chunk in chunks)


def test_question_words_do_not_weigh_and_table_talk_finds_book_terms():
    # O mesmo nome vale igual; uma pista vale menos que a palavra dita.
    assert query_weights("Como funciona agarrar alguém?") == {"agarr": 1, "imobiliz": 1}
    weights = query_weights("E se eu cair?")
    assert 0 < weights["qued"] < weights["cair"] == 1


def test_search_accepts_spelling_mistake_and_plural(client):
    acervo = client.app.state.acervo.load()
    assert acervo.search("quantos minutos assa uma broua?", 1)[0].titulo == "Cozinha"
    assert acervo.search("chuvas de queijos", 1)[0].referencia == SPELL
    assert acervo.search("xyzw", 5) == []
    assert LexicalIndex([]).search("pão", 5) == []


def test_books_imported_again_are_read_again(client, settings):
    loader = client.app.state.acervo
    before = loader.load()
    assert loader.load() is before
    save(build_book(spell_range="99 metros"), "def", settings.knowledge_path)
    assert "99 metros" in loader.load().search("chuva de queijo", 1)[0].texto


# Computador e perfis


@pytest.mark.parametrize(
    ("memoria", "video", "perfil"),
    [(4, 0, "livros"), (7.8, 0, "leve"), (15.7, 0, "medio"), (7.8, 8, "medio"), (16, 12, "alto")],
)
def test_profile_fits_the_computer(memoria, video, perfil):
    assert recommend(Computador(memoria, video, "")) == perfil


def test_reads_this_computer():
    assert read_computer().memoria_gb > 0


def test_state_and_choice(client, ollama, settings):
    state = client.get(URL).json()
    assert state["ollama"] and state["pronto"]
    assert (state["recomendado"], state["perfil"]) == ("leve", "leve")
    assert state["modelo"] == POR_ID["leve"].modelo
    state = client.put(f"{URL}/configuracao", json={"perfil": "medio"}).json()
    assert (state["perfil"], state["pronto"]) == ("medio", False)
    # O modelo anterior sai da memória.
    assert ollama.pedidos[-1][1] == {"model": "ministral-3:3b", "keep_alive": 0, "stream": False}
    assert json.loads(settings.ai_settings_path.read_text(encoding="utf-8"))["perfil"] == "medio"
    state = client.put(f"{URL}/configuracao", json={"modelo": "outro:7b"}).json()
    assert (state["perfil"], state["modelo"]) == ("leve", "outro:7b")
    assert client.put(f"{URL}/configuracao", json={"modelo": "a b; c"}).status_code == 422


def test_broken_settings_file_returns_to_recommended(client, settings):
    settings.ai_settings_path.write_text("{quebrado", encoding="utf-8")
    assert client.get(URL).json()["perfil"] == "leve"


def test_download_shows_progress(client):
    response = client.post(f"{URL}/baixar", json={"modelo": "qwen3.5:4b-q4_K_M"})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert [(e["baixado"], e["total"]) for e in events[:-1]] == [(40, 100), (40, 110), (100, 110)]
    assert events[-1]["tipo"] == "fim"
    assert "qwen3.5:4b-q4_K_M" in client.get(URL).json()["modelos_instalados"]


@pytest.mark.parametrize(
    "url", ["http://exemplo.com:11434", "https://127.0.0.1", "ftp://localhost"]
)
def test_only_this_computer_receives_book_text(url):
    with pytest.raises(ValueError, match="neste computador"):
        Ollama(url)


# Consultor


def test_answer_arrives_in_parts_with_book_and_page(client, ollama):
    ollama.resposta = ["Causa ", "2d6 de dano [1]."]
    events = ask(client, "Quanto dano faz a chuva de queijo?")
    assert [event["tipo"] for event in events] == ["fontes", "texto", "texto", "fim"]
    source = events[0]["fontes"][0]
    assert (source["referencia_id"], source["referencia"]["pagina"]) == (SPELL, 5)
    assert events[-1] == {
        "tipo": "fim", "situacao": "respondida", "texto": "Causa 2d6 de dano [1].",
        "citadas": [1], "avisos": [], "modelo": "ministral-3:3b",
    }  # fmt: skip
    body = ollama.pedidos[-1][1]
    assert body["think"] is False and body["options"]["num_ctx"] == 4096
    assert "[1] Magias › Chuva de Queijo (Livro Fictício, p. 5)" in body["messages"][1]["content"]


def test_invented_citation_and_number_are_reported(client, ollama):
    ollama.resposta = ["Causa 9d12 de dano [7]."]
    end = ask(client, "Quanto dano faz a chuva de queijo?")[-1]
    assert end["texto"] == "Causa 9d12 de dano."
    assert end["citadas"] == []
    assert len(end["avisos"]) == 2 and "9d12" in end["avisos"][1]


def test_says_when_books_do_not_answer(client, ollama):
    ollama.resposta = ["Não encontrei."]
    assert ask(client, "A chuva de queijo cura?")[-1]["situacao"] == "nao_encontrada"
    asked = len(ollama.pedidos)
    # Sem nenhum trecho, o modelo nem é chamado.
    assert ask(client, "xyzw")[-1]["situacao"] == "nao_encontrada"
    assert len(ollama.pedidos) == asked


def test_works_without_model(client, settings, ollama):
    client.put(f"{URL}/configuracao", json={"perfil": "livros"})
    events = ask(client, "chuva de queijo")
    assert [event["tipo"] for event in events] == ["fontes", "fim"]
    assert events[-1]["situacao"] == "trechos" and events[-1]["avisos"] == []
    client.put(f"{URL}/configuracao", json={"perfil": "medio"})
    end = ask(client, "chuva de queijo")[-1]
    assert end["situacao"] == "trechos" and "não foi baixado" in end["avisos"][0]


def test_works_with_ollama_closed(client):
    client.app.state.fornecedor = Ollama("http://127.0.0.1:1")
    state = client.get(URL).json()
    assert not state["ollama"] and not state["pronto"]
    events = ask(client, "chuva de queijo")
    assert events[0]["fontes"] and "Ollama não está aberto" in events[-1]["avisos"][0]
    assert client.post(f"{URL}/liberar").status_code == 200


def test_model_leaves_memory_every_few_answers(client, ollama):
    for _ in range(6):
        ask(client, "chuva de queijo")
    kept = [body["keep_alive"] for path, body in ollama.pedidos if path == "/api/chat"]
    assert kept == ["5m", "5m", "5m", "5m", 0, "5m"]


def test_failure_in_the_middle_is_told(client, ollama):
    ollama.erro = "model requires more system memory"
    assert "Faltou memória" in ask(client, "chuva de queijo")[-1]["detalhe"]


def test_follow_up_uses_the_previous_question_and_a_new_subject_does_not(client):
    fontes = ask(client, "Assar pão?", anterior="Como é a chuva de queijo?")[0]["fontes"]
    assert SPELL not in {fonte["referencia_id"] for fonte in fontes}
    fontes = ask(client, "e o alcance?", anterior="Como é a chuva de queijo?")[0]["fontes"]
    assert fontes[0]["referencia_id"] == SPELL


def test_person_decisions_reach_the_answer(client):
    book = f"/api/biblioteca/registros/{SPELL}"
    correction = {"campo": "alcance", "valor": "20 metros", "motivo": "errata"}
    assert client.put(f"{book}/correcoes", json=correction).status_code == 200
    text = ask(client, "chuva de queijo")[0]["fontes"][0]["texto"]
    assert text.startswith("Correção conferida pela mesa: alcance é 20 metros, e não 10 metros.")
    client.put(f"{book}/revisao", json={"decisao": "rejeitado", "observacao": ""})
    assert SPELL not in {f["referencia_id"] for f in ask(client, "chuva de queijo")[0]["fontes"]}


def test_house_rule_in_force_comes_first_only_in_its_campaign(client):
    campanha = client.post("/api/campanhas", json={"nome": "Queijaria"}).json()["id"]
    new = {"campanha_id": campanha, "tipo": "regra", "nome": "Queijo derretido"}
    rule = client.post("/api/entidades", json=new).json()["id"]
    dados = {"situacao": "Em teste", "texto": "Queijo causa 3d6.", "registro": SPELL}
    client.patch(f"/api/entidades/{rule}", json={"dados": dados})

    def first(**data):
        return ask(client, "dano da chuva de queijo", **data)[0]["fontes"][0]

    assert first(campanha_id=campanha)["tipo"] == "registro"
    client.patch(f"/api/entidades/{rule}", json={"dados": {**dados, "situacao": "Valendo"}})
    house = first(campanha_id=campanha)
    assert (house["tipo"], house["referencia"], house["texto"]) == (
        "regra",
        None,
        "Queijo causa 3d6.",
    )
    assert first()["tipo"] == "registro"
    missing = {"pergunta": "queijo", "campanha_id": "nao-existe"}
    assert client.post(f"{URL}/perguntar", json=missing).status_code == 404


@pytest.mark.parametrize(
    ("answer", "missing"),
    [
        ("Custa 1500 PO [1].", []),
        ("Custa 1.500 PO [1].", []),
        ("São 3 dados [1].", []),
        ("Causa 8 dados [1].", []),
        ("Anda 1,5 metro [1].", ["1,5"]),
        ("Pergunta com 7 [1].", []),
        ("Custa 15 PO e 15 PO [1].", ["15"]),
    ],
)
def test_numbers_need_a_source(answer, missing):
    source = [("Preços", "Armadura: 1.500 PO. Joga três vezes 8d6.")]
    assert check(answer, "e com 7?", source).numeros_sem_fonte == missing


# Com os livros importados


@pytest.mark.skipif(not BOOKS.is_file(), reason="os livros não foram importados")
def test_search_finds_the_right_passage_in_the_real_books():
    acervo = AcervoLoader(KnowledgeDatabase(BOOKS)).load()
    if {item.livro for item in acervo.trechos} < {"phb", "dmg"}:
        pytest.skip("precisa dos dois livros")
    assert measure_search(acervo, answerable()) >= 0.9


# Criação


def test_suggestion_uses_campaign_and_saves_nothing(client, ollama):
    campanha = client.post("/api/campanhas", json={"nome": "Queijaria"}).json()["id"]
    lugar = {"campanha_id": campanha, "tipo": "localizacao", "nome": "Vila Broa"}
    client.post("/api/entidades", json=lugar)
    ollama.resposta = [
        '{"nome": "Dona Fermenta", "atitude": "Furiosa", ',
        '"medos": ["Ratos", "Mofo"], "segredo": " **Sabe** voar. ", "alinhamento": "Do contra", ',
        '"motivacao": "Vender pão. Quer achar um", "estatisticas": "CR 9"}',
    ]
    data = {"tipo": "pnj", "pedido": "uma padeira", "campanha_id": campanha}
    proposal = client.post(f"{URL}/criar", json=data).json()
    fields = {item["chave"]: item["texto"] for item in proposal["campos"]}
    assert proposal["nome"] == "Dona Fermenta"
    assert (fields["segredo"], fields["medos"], fields["atitude"]) == (
        "Sabe voar.",
        "Ratos\nMofo",
        "",
    )
    assert fields["motivacao"] == "Vender pão."
    assert "estatisticas" not in fields and "historico" not in fields
    body = ollama.pedidos[-1][1]
    message = body["messages"][1]["content"]
    assert all(text in message for text in ("Queijaria", "Vila Broa", "uma padeira"))
    asked = body["format"]["properties"]
    assert "estatisticas" not in asked
    assert next(iter(asked)) == "ideia" and "ideia" not in fields
    assert "Neutro" in asked["alinhamento"]["enum"] and fields["alinhamento"] == ""
    assert asked["ocupacao"]["maxLength"] == 60
    assert len(client.get("/api/entidades", params={"campanha_id": campanha}).json()) == 1


def test_creation_explains_what_is_missing(client, ollama):
    ollama.resposta = ['{"nome": "Cort']
    assert "não terminou" in client.post(f"{URL}/criar", json={"tipo": "pnj"}).json()["detail"]
    client.put(f"{URL}/configuracao", json={"perfil": "livros"})
    assert client.post(f"{URL}/criar", json={"tipo": "pnj"}).status_code == 409
    assert client.post(f"{URL}/criar", json={"tipo": "regra"}).status_code == 422


def test_book_names_go_with_the_question(client, ollama):
    ask(client, "Agarrar queijo?")
    message = ollama.pedidos[-1][1]["messages"][1]["content"]
    assert "Nos livros, “agarrar” se chama “imobilizar”." in message

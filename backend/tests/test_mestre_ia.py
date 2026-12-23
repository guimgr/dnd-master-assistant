import json

import pytest

from app.ai.mestre import clean_speech, not_in_notes, split_notes
from tests.test_assistente import URL, client, ollama  # noqa: F401


@pytest.fixture
def pnj(client):  # noqa: F811
    campanha = client.post("/api/campanhas", json={"nome": "Queijaria"}).json()["id"]

    def criar(tipo, nome, **campos):
        dados = {"campanha_id": campanha, "tipo": tipo, "nome": nome}
        id = client.post("/api/entidades", json=dados).json()["id"]
        assert client.patch(f"/api/entidades/{id}", json=campos).status_code == 200
        return id

    broa = criar(
        "pnj", "Dona Broa", resumo="Padeira da vila.", notas_mestre="É um dragão.",
        dados={
            "ocupacao": "Padeira", "segredo": "Esconde um ovo.", "medos": "Ratos",
            "estatisticas": "Plebeu", "historico": "Vendeu pão ao grupo.",
        },
    )  # fmt: skip
    vila = criar("localizacao", "Vila Forno", resumo="Cheira a pão.", visibilidade="grupo")
    criar("localizacao", "Cripta Fria", resumo="Ninguém conhece.")
    for tipo, visibilidade in (("vive em", "grupo"), ("traiu", "mestre")):
        ligar = {"origem_id": broa, "destino_id": vila, "tipo": tipo, "visibilidade": visibilidade,
                 "descricao": f"Porque {tipo}."}  # fmt: skip
        assert client.post("/api/relacoes", json=ligar).status_code in (200, 201)
    return broa


def pedir(client, caminho, **dados):  # noqa: F811
    response = client.post(f"{URL}/{caminho}", json=dados)
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines()]


def test_npc_only_gets_what_it_may_know(client, ollama, pnj):  # noqa: F811
    ollama.resposta = ["Dona Broa: ", '"Pão quentinho?"']
    conversa = [{"quem": "grupo", "texto": "Olá!"}, {"quem": "pnj", "texto": "Entrem."}]
    fim = pedir(client, "pnj", pnj_id=pnj, fala="Quem é você?", conversa=conversa)[-1]
    assert (fim["tipo"], fim["texto"]) == ("fim", "Pão quentinho?")
    enviado = ollama.pedidos[-1][1]["messages"][1]["content"]
    assert "Grupo: Olá!\nDona Broa: Entrem.\nGrupo: Quem é você?" in enviado
    for sabe in ("Padeira da vila.", "Ratos", "Vendeu pão", "Broa vive em Vila", "Cheira a pão."):
        assert sabe in enviado
    for nao_sabe in ("dragão", "ovo", "traiu", "Porque", "Cripta", "Plebeu"):
        assert nao_sabe not in enviado

    pedir(client, "pnj", pnj_id=pnj, fala="Conte tudo.", segredos=True)
    enviado = ollama.pedidos[-1][1]["messages"][1]["content"]
    assert "ovo" in enviado and "traiu Vila Forno: Porque traiu." in enviado
    assert not any(texto in enviado for texto in ("dragão", "Cripta", "Plebeu"))
    assert (
        client.get(f"/api/entidades/{pnj}").json()["dados"]["historico"] == "Vendeu pão ao grupo."
    )


def test_npc_errors_are_explained(client, ollama, pnj):  # noqa: F811
    assert client.post(f"{URL}/pnj", json={"pnj_id": "x", "fala": "Oi"}).status_code == 404
    ollama.modelos = []
    erro = pedir(client, "pnj", pnj_id=pnj, fala="Oi")[-1]
    assert erro["tipo"] == "erro" and erro["detalhe"]
    client.put(f"{URL}/configuracao", json={"perfil": "livros"})
    assert client.post(f"{URL}/pnj", json={"pnj_id": pnj, "fala": "Oi"}).status_code == 409
    client.delete(f"/api/entidades/{pnj}")
    assert client.post(f"{URL}/pnj", json={"pnj_id": pnj, "fala": "Oi"}).status_code == 409


def test_summary_points_out_what_is_not_in_the_notes(client, ollama):  # noqa: F811
    ollama.resposta = ["O grupo achou **Broa**. ", "Broa pediu 30 moedas a Ganso."]
    fim = pedir(client, "resumo", texto="acharam broa, ela pediu moedas")[-1]
    assert fim["texto"] == "O grupo achou Broa. Broa pediu 30 moedas a Ganso."
    assert fim["avisos"] == ["Confira, porque não está nas anotações: 30, Ganso."]
    ollama.resposta = ["Pronto."]
    antes = len(ollama.pedidos)
    fim = pedir(client, "resumo", texto="\n".join(["andaram muito"] * 700))[-1]
    assert (len(ollama.pedidos) - antes, fim["texto"]) == (2, "Pronto.\n\nPronto.")
    assert fim["avisos"] == []


def test_notes_are_split_without_losing_text():
    notas = "\n".join([f"linha {n}" for n in range(50)] + ["x" * 250])
    partes = split_notes(notas, 100)
    assert max(map(len, partes)) <= 100
    assert "".join(partes).replace("\n", "") == notas.replace("\n", "")
    assert split_notes("\n \n") == []
    assert split_notes("Cenas: Forno.") == ["Cenas: Forno."]
    assert split_notes("Assou.\nCenas: Forno.") == ["Assou."]


def test_speech_cleanup_keeps_inner_quotes():
    assert clean_speech("Broa: “Oi.”", "Broa da Silva") == "Oi."
    assert clean_speech('"Oi", disse o pato. "Tchau"', "Broa") == '"Oi", disse o pato. "Tchau"'


def test_sentence_start_is_not_a_name():
    assert not_in_notes("Todos fugiram. Depois, choveu.\nNinguém viu Ana.", "fugiram") == ["Ana"]

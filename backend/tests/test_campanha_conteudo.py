import json

import pytest

from app.models import Personagem
from app.rules_engine import renome
from app.schemas.entidade import CAMPOS

TIPOS = list(CAMPOS)


@pytest.fixture
def campanha(client):
    return client.post("/api/campanhas", json={"nome": "Lagoa"}).json()["id"]


def criar(client, campanha, tipo="pnj", nome="Mira", **campos):
    response = client.post(
        "/api/entidades", json={"campanha_id": campanha, "tipo": tipo, "nome": nome}
    )
    assert response.status_code == 201
    return editar(client, response.json()["id"], **campos) if campos else response.json()


def editar(client, entidade_id, **campos):
    response = client.patch(f"/api/entidades/{entidade_id}", json=campos)
    assert response.status_code == 200, response.text
    return response.json()


def ligar(client, origem, tipo, espera=201, **destino):
    response = client.post("/api/relacoes", json={"origem_id": origem, "tipo": tipo, **destino})
    assert response.status_code == espera, response.text
    return response.json()


def personagem(client, campanha, nome="Broa"):
    """Direto no banco: criar uma ficha pela API exige o Livro do Jogador importado."""
    session = next(client.app.state.database.session())
    item = Personagem(nome=nome, campanha_id=campanha, ficha={}, estado={})
    session.add(item)
    session.commit()
    return item.id


# Entidades


def test_fields_are_merged_one_by_one(client, campanha):
    mira = criar(client, campanha, dados={"especie": "Pato", "segredo": "Teme gansos"})
    updated = editar(client, mira["id"], dados={"segredo": ""}, resumo="Dona da ponte")
    assert updated["dados"] == {"especie": "Pato"}
    assert updated["resumo"] == "Dona da ponte"
    assert client.get(f"/api/entidades/{mira['id']}").json() == updated


@pytest.mark.parametrize(
    "campos",
    [
        {"dados": {"inventado": "x"}},
        {"dados": {"atitude": "Curiosa"}},
        {"visibilidade": "todos"},
        {"nome": " "},
        {"renome": {"grupo": 1}},
    ],
)
def test_invalid_fields_are_rejected(client, campanha, campos):
    mira = criar(client, campanha)
    assert client.patch(f"/api/entidades/{mira['id']}", json=campos).status_code == 422


def test_list_filters_and_trash(client, campanha):
    outra = client.post("/api/campanhas", json={"nome": "Outra"}).json()["id"]
    mira = criar(client, campanha)
    criar(client, campanha, "faccao", "Bando")
    criar(client, outra, "pnj", "Zeca")

    def nomes(filtro):
        return [item["nome"] for item in client.get(f"/api/entidades?{filtro}").json()]

    assert nomes("") == ["Bando", "Mira", "Zeca"]
    assert nomes(f"campanha_id={campanha}&tipo=pnj") == ["Mira"]
    url = f"/api/entidades/{mira['id']}"
    assert client.delete(url).status_code == 200
    assert client.patch(url, json={"nome": "X"}).status_code == 409
    assert (nomes("tipo=pnj"), nomes("excluidas=true")) == (["Zeca"], ["Mira"])
    assert client.post(f"{url}/restaurar").status_code == 200
    client.delete(f"/api/campanhas/{outra}")
    assert nomes("tipo=pnj") == ["Mira"]


# Relações


def test_relations_are_seen_from_both_sides(client, campanha):
    mira, porto = criar(client, campanha), criar(client, campanha, "localizacao", "Porto")
    broa = personagem(client, campanha)
    ligar(client, mira["id"], "vive em", destino_id=porto["id"])
    detail = ligar(client, mira["id"], "conhece", personagem_id=broa)
    assert [
        (r["tipo"], r["destino"]["nome"], r["destino"]["tipo"]) for r in detail["relacoes"]
    ] == [
        ("vive em", "Porto", "localizacao"),
        ("conhece", "Broa", "personagem"),
    ]
    seen = client.get(f"/api/entidades/{porto['id']}").json()["relacoes"]
    assert [(r["origem"]["nome"], r["tipo"]) for r in seen] == [("Mira", "vive em")]

    changed = client.patch(f"/api/relacoes/{seen[0]['id']}", json={"tipo": "governa"}).json()
    assert changed["tipo"] == "governa"
    assert client.delete(f"/api/relacoes/{seen[0]['id']}").status_code == 200
    assert client.get(f"/api/entidades/{porto['id']}").json()["relacoes"] == []


def test_relation_hides_with_the_trash_and_comes_back(client, campanha):
    mira, porto = criar(client, campanha), criar(client, campanha, "localizacao", "Porto")
    ligar(client, mira["id"], "vive em", destino_id=porto["id"])
    url = f"/api/entidades/{porto['id']}"
    client.delete(url)
    assert client.get(f"/api/entidades/{mira['id']}").json()["relacoes"] == []
    client.post(f"{url}/restaurar")
    assert len(client.get(f"/api/entidades/{mira['id']}").json()["relacoes"]) == 1


def test_invalid_relations(client, campanha):
    outra = client.post("/api/campanhas", json={"nome": "Outra"}).json()["id"]
    mira, zeca = criar(client, campanha)["id"], criar(client, outra)["id"]
    ligar(client, mira, "conhece", 422, destino_id=zeca)
    ligar(client, mira, "conhece", 422, personagem_id=personagem(client, outra))
    ligar(client, mira, "conhece", 422, destino_id=mira)
    ligar(client, mira, "conhece", 422)
    ligar(client, mira, " ", 422, destino_id=zeca)
    ligar(client, mira, "conhece", 404, personagem_id="nada")


# Renome


@pytest.mark.parametrize(("valor", "quantos"), [(0, 0), (2, 0), (3, 2), (9, 2), (10, 3), (50, 4)])
def test_renown_benefits(valor, quantos):
    """Livro do Mestre, p. 101"""
    result = renome.avaliar(valor)
    assert len(result.beneficios) == quantos
    assert (result.ref.livro, result.ref.pagina) == ("dmg", 101)


def test_renown_never_goes_below_zero():
    with pytest.raises(ValueError):
        renome.avaliar(-1)


def test_renown_of_group_and_character(client, campanha):
    bando, broa = criar(client, campanha, "faccao", "Bando"), personagem(client, campanha)
    detail = editar(client, bando["id"], renome={"grupo": 2, broa: 10})
    assert [(r["nome"], r["renome"]["valor"]) for r in detail["renome"]] == [
        ("Grupo", 2),
        ("Broa", 10),
    ]
    assert [r["chave"] for r in editar(client, bando["id"], renome={"grupo": None})["renome"]] == [
        broa
    ]
    url = f"/api/entidades/{bando['id']}"
    assert client.patch(url, json={"renome": {broa: -1}}).status_code == 422
    assert client.patch(url, json={"renome": {"outro": 1}}).status_code == 422


# Visão dos jogadores


@pytest.mark.parametrize("tipo", TIPOS)
def test_players_never_see_private_data(client, campanha, tipo):
    def valor(campo, prefixo):
        return campo.opcoes[0] if campo.opcoes else f"{prefixo} {campo.chave}"

    campos = CAMPOS[tipo]
    dados = {c.chave: valor(c, "ABERTO" if c.publico else "SEGREDO") for c in campos}
    visivel = criar(
        client, campanha, tipo, "Visível", dados=dados, resumo="ABERTO resumo",
        notas_mestre="SEGREDO notas", visibilidade="grupo",
    )  # fmt: skip
    oculta = criar(client, campanha, tipo, "SEGREDO nome", dados=dados, resumo="SEGREDO")
    ligar(client, visivel["id"], "SEGREDO liga", destino_id=oculta["id"], visibilidade="grupo")

    view = client.get(f"/api/campanhas/{campanha}/jogadores").json()
    assert "SEGREDO" not in json.dumps(view, ensure_ascii=False)
    assert view["relacoes"] == []
    (shown,) = view["entidades"]
    assert shown["resumo"] == "ABERTO resumo"
    assert [c["rotulo"] for c in shown["campos"]] == [c.rotulo for c in campos if c.publico]


def test_players_see_relations_only_when_everything_is_visible(client, campanha):
    mira = criar(client, campanha, visibilidade="grupo")
    porto = criar(client, campanha, "localizacao", "Porto", visibilidade="grupo")
    detail = ligar(client, mira["id"], "vive em", destino_id=porto["id"], descricao="SEGREDO")
    url = f"/api/campanhas/{campanha}/jogadores"
    assert client.get(url).json()["relacoes"] == []
    client.patch(f"/api/relacoes/{detail['relacoes'][0]['id']}", json={"visibilidade": "grupo"})
    view = client.get(url).json()
    assert [(r["origem"]["nome"], r["destino"]["nome"]) for r in view["relacoes"]] == [
        ("Mira", "Porto")
    ]
    assert "SEGREDO" not in json.dumps(view)


def test_players_see_only_the_recap_of_a_session(client, campanha):
    client.patch(f"/api/campanhas/{campanha}", json={"notas_mestre": "SEGREDO"})
    sessao = client.post("/api/sessoes", json={"campanha_id": campanha, "titulo": "Um"}).json()
    url, view = f"/api/sessoes/{sessao['id']}", f"/api/campanhas/{campanha}/jogadores"
    client.patch(
        url,
        json={
            "resumo": "O grupo chegou.", "notas_mestre": "SEGREDO", "objetivos": "SEGREDO",
            "pistas": [{"id": "1", "texto": "SEGREDO"}],
        },
    )  # fmt: skip
    assert client.get(view).json()["sessoes"] == []
    client.patch(url, json={"visibilidade": "grupo"})
    data = client.get(view).json()
    assert data["sessoes"] == [
        {"numero": 1, "titulo": "Um", "data": "", "resumo": "O grupo chegou."}
    ]
    assert "SEGREDO" not in json.dumps(data)


# Sessões


def test_session_keeps_parts_and_history(client, campanha):
    sessao = client.post("/api/sessoes", json={"campanha_id": campanha}).json()
    url = f"/api/sessoes/{sessao['id']}"
    client.patch(url, json={"cenas": [{"id": "a", "titulo": "Ponte", "tipo": "social"}]})
    updated = client.patch(url, json={"objetivos": "Chegar", "data": "2026-12-23"}).json()
    assert updated["dados"]["objetivos"] == "Chegar"
    assert updated["dados"]["cenas"][0]["chance"] == "certo"
    assert client.get(url).json() == updated
    assert client.patch(url, json={"data": "23/12"}).status_code == 422
    assert client.patch(url, json={"cenas": [{"id": "a", "tipo": "luta"}]}).status_code == 422


def test_next_session_carries_what_is_pending(client, campanha):
    sessao = client.post("/api/sessoes", json={"campanha_id": campanha}).json()
    url = f"/api/sessoes/{sessao['id']}"
    client.patch(
        url,
        json={
            "resumo": "Cruzaram a ponte.",
            "objetivos": "Cruzar",
            "cenas": [{"id": "a", "feita": True}, {"id": "b", "titulo": "Torre"}],
            "pistas": [{"id": "a", "texto": "Chave", "feito": True}, {"id": "b", "texto": "Mapa"}],
            "recompensas": [{"id": "a", "texto": "Anel"}],
            "registro": [{"id": "a", "texto": "Fim", "em": "2026-12-23T01:00:00Z"}],
        },
    )
    following = client.post(f"{url}/proxima").json()
    assert (following["numero"], following["anterior"]) == (2, "Cruzaram a ponte.")
    dados = following["dados"]
    assert [item["titulo"] for item in dados["cenas"]] == ["Torre"]
    assert [item["texto"] for item in dados["pistas"]] == ["Mapa"]
    assert [item["texto"] for item in dados["recompensas"]] == ["Anel"]
    assert (dados["registro"], dados["objetivos"]) == ([], "")


def test_session_trash_never_repeats_a_number(client, campanha):
    def nova():
        return client.post("/api/sessoes", json={"campanha_id": campanha}).json()

    nova()
    segunda = nova()
    url = f"/api/sessoes/{segunda['id']}"
    client.delete(url)
    assert client.patch(url, json={"titulo": "X"}).status_code == 409
    assert nova()["numero"] == 3
    client.post(f"{url}/restaurar")
    assert [s["numero"] for s in client.get("/api/sessoes").json()] == [3, 2, 1]


def test_house_rule_shows_the_text_but_not_the_reason(client):
    campanha = client.post("/api/campanhas", json={"nome": "Lagoa"}).json()["id"]
    novo = {"campanha_id": campanha, "tipo": "regra", "nome": "Dado no chão"}
    regra = client.post("/api/entidades", json=novo).json()["id"]
    dados = {
        "situacao": "Em teste", "texto": "Joga de novo.", "motivo": "O pato rouba dados.",
        "registro": "phb:x:y",
    }  # fmt: skip
    client.patch(f"/api/entidades/{regra}", json={"dados": dados, "visibilidade": "grupo"})
    resposta = client.get(f"/api/campanhas/{campanha}/jogadores")
    (vista,) = resposta.json()["entidades"]
    assert [campo["texto"] for campo in vista["campos"]] == ["Em teste", "Joga de novo."]
    assert "pato" not in resposta.text and "phb:x:y" not in resposta.text
    errada = {"dados": {"situacao": "Talvez"}}
    assert client.patch(f"/api/entidades/{regra}", json=errada).status_code == 422

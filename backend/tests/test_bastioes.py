"""Bastiões com um catálogo inventado. A conferência com o livro está em test_motor_com_livro.py."""

from itertools import cycle

import pytest
from sqlalchemy.orm import Session

from app.models import Personagem
from app.rules_engine.base import Ref
from app.rules_engine.bastiao import Bastiao, Defensor, Instalacao
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.eventos_bastiao import SIM, passar_dias, resolver, sortear_evento
from app.rules_engine.ordens import PO, Contexto, ItemMagico, OrdemInvalida, emitir
from app.schemas.personagem import EstadoDados, FichaDados


def especial(tipo, **campos):
    return Instalacao(tipo, tipo.title(), f"dmg:instalacao_bastiao:{tipo}", "Espaçoso", 1, **campos)


def equipamento(nome, custo_po):
    dados = {"custo_pc": custo_po * PO, "detalhes": {}}
    chave = f"phb:equipamento:{nome.lower()}"
    return Registro(chave, nome, "equipamento", Ref("phb", 1), dados)


def contexto(*instalacoes, dados=(1,), nivel=9, **estado):
    fila, ids = cycle(dados), iter(range(1_000))
    return Contexto(
        bastiao=Bastiao(instalacoes=list(instalacoes), **estado),
        nivel=nivel,
        catalogo=Catalogo([equipamento("Banjo", 50), equipamento("Vela", 1)]),
        itens={"Bélicos": {"Clava do pato": ItemMagico("Incomum", None)}},
        dado=lambda lados: next(fila),
        novo_id=lambda: f"n{next(ids)}",
        sortear=lambda titulo: (f"{titulo}!", None),
    )


def passar(c, turno=1, dias=7, *, zelar=False, continuam=False):
    return passar_dias(c, turno, dias, zelar=zelar, trabalhos_continuam=continuam)


# Ordens


def test_order_takes_its_days_and_occupies_the_facility():
    oficina = especial("oficina")
    c = contexto(oficina)
    valores = {"equipamento": "phb:equipamento:banjo", "quantidade": "2"}
    trabalho = emitir(c, 1, oficina, "aventura", valores)
    # 100 PO de preço: 10 dias e 50 PO de material.
    assert (trabalho.dias, trabalho.custo_pc) == (10, 50 * PO)
    assert passar(c) == []
    with pytest.raises(OrdemInvalida, match="ocupada"):
        emitir(c, 2, oficina, "aventura", valores)
    passar(c, 2)
    assert (oficina.trabalho, c.bastiao.guardados[0].quantidade) == (None, 2)


def test_magic_item_asks_for_level_and_costs_by_rarity():
    ferreiro = especial("oficina-de-ferreiro")
    with pytest.raises(OrdemInvalida, match="nível 9"):
        emitir(contexto(ferreiro, nivel=5), 1, ferreiro, "item-magico", {"item": "Clava do pato"})
    trabalho = emitir(
        contexto(ferreiro), 1, ferreiro, "item-magico", {"item": "Clava do pato", "base": "2"}
    )
    assert (trabalho.dias, trabalho.custo_pc) == (10, 202 * PO)


def test_agreed_price_and_days_replace_the_book():
    ferreiro = especial("oficina-de-ferreiro")
    trabalho = emitir(
        contexto(ferreiro), 1, ferreiro, "item-magico", {"item": "Clava do pato"},
        custo_pc=0, dias=5,
    )  # fmt: skip
    assert (trabalho.dias, trabalho.custo_pc) == (5, 0)


def test_barracks_recruit_up_to_what_fits():
    quartel = especial("quartel")
    c = contexto(quartel, defensores=[Defensor(str(i), "X", "quartel") for i in range(10)])
    emitir(c, 1, quartel, "defensores", {"quantos": "4"})
    passar(c)
    assert len(c.bastiao.defensores) == 12
    with pytest.raises(OrdemInvalida, match="ocupado"):
        emitir(c, 2, quartel, "defensores", {"quantos": "1"})


def test_selling_pays_more_at_higher_levels():
    for nivel, total in ((5, 110), (9, 120), (13, 150), (17, 200)):
        armazem = especial("armazem")
        c = contexto(armazem, nivel=nivel)
        emitir(c, 1, armazem, "vender", {"valor": "100"})
        passar(c)
        assert c.renda_pc == total * PO


def test_arsenal_price_follows_defenders_and_smithy():
    arsenal = especial("arsenal")
    defensores = [Defensor("a", "A"), Defensor("b", "B")]
    c = contexto(arsenal, defensores=defensores)
    assert emitir(c, 1, arsenal, "estoque", {}).custo_pc == 300 * PO
    c = contexto(outro := especial("arsenal"), especial("oficina-de-ferreiro"),
                 defensores=defensores)  # fmt: skip
    assert emitir(c, 1, outro, "estoque", {}).custo_pc == 150 * PO


def test_double_garden_gives_two_harvests():
    jardim = especial("jardim", ampliada=True, preparo=["Decorativo", "Horta de alimentos"])
    c = contexto(jardim)
    emitir(c, 1, jardim, "colher", {"colheita_0": "10 velas", "colheita_1": "100 dias de rações"})
    passar(c)
    assert [(g.nome, g.quantidade) for g in c.bastiao.guardados] == [("Vela", 10), ("Rações", 100)]


def test_theater_rehearses_before_the_shows_end():
    teatro = especial("teatro")
    c = contexto(teatro, nivel=13)
    emitir(c, 1, teatro, "evento", {"producao": "O Pato"})
    assert passar(c, 1) == []
    assert "d8" in passar(c, 2)[0][1][0]
    assert "apresentações" in passar(c, 3)[0][1][0]


@pytest.mark.parametrize("valores", [{}, {"quantos": "9"}, {"quantos": "-1"}, {"quantos": "x"}])
def test_bad_answers_are_refused(valores):
    quartel = especial("quartel")
    with pytest.raises(OrdemInvalida):
        emitir(contexto(quartel), 1, quartel, "defensores", valores)


def test_maintain_pauses_work_unless_the_table_agrees():
    for continuam, faltam in ((False, 14), (True, 7)):
        teatro = especial("teatro")
        c = contexto(teatro)
        emitir(c, 1, teatro, "evento", {"producao": "O Pato"}, dias=14)
        passar(c, zelar=True, continuam=continuam)
        assert teatro.trabalho.faltam == faltam


# Eventos


def test_attack_kills_one_defender_for_each_one():
    c = contexto(defensores=[Defensor(str(i), f"D{i}") for i in range(3)], dados=(1, 1, 2, 3, 4, 5))
    sortear_evento(c, 1, 51)
    assert len(c.bastiao.defensores) == 1


def test_walls_lieutenants_and_arsenal_soften_the_attack():
    lados = []
    c = contexto(
        arsenal := especial("arsenal", abastecido=True),
        defensores=[Defensor("a", "A")], muralha_completa=True, tenentes=1,
    )  # fmt: skip
    c.dado = lambda n: lados.append(n) or 2
    sortear_evento(c, 1, 51)
    assert (lados, arsenal.abastecido) == ([8, 8, 8], False)


def test_attack_without_defenders_stops_a_facility_for_one_turn():
    biblioteca = especial("biblioteca")
    c = contexto(biblioteca)
    sortear_evento(c, 3, 55)
    with pytest.raises(OrdemInvalida, match="fora de uso"):
        emitir(c, 4, biblioteca, "conhecimento", {"assunto": "Patos"})
    assert emitir(c, 5, biblioteca, "conhecimento", {"assunto": "Patos"})


def test_friendly_monster_defends_once():
    c = contexto(monstro_amigo=True, defensores=[Defensor("a", "A")], refugiados=3)
    sortear_evento(c, 1, 51)
    assert (c.bastiao.monstro_amigo, len(c.bastiao.defensores), c.bastiao.refugiados) == (
        False, 1, 0,
    )  # fmt: skip


def test_bribe_keeps_the_hireling():
    biblioteca = especial("biblioteca")
    c = contexto(biblioteca, dados=(1, 3))
    evento = sortear_evento(c, 1, 56)
    assert resolver(c, 1, evento, SIM) == (300 * PO, None)
    assert biblioteca.fora_ate == 0
    with pytest.raises(OrdemInvalida):
        resolver(c, 1, evento, SIM)


def test_opportunity_never_repeats_itself():
    c = contexto(dados=(77, 79, 51))
    evento = sortear_evento(c, 1, 77)
    pago, seguinte = resolver(c, 1, evento, SIM)
    assert (pago, seguinte.nome) == (500 * PO, "Ataque")


def test_help_with_a_low_roll_halves_the_reward_and_loses_a_defender():
    c = contexto(defensores=[Defensor("a", "A")], dados=(4, 3, 1))
    resolver(c, 1, sortear_evento(c, 1, 80), "1")
    assert (c.renda_pc, c.bastiao.defensores) == (150 * PO, [])


def test_inner_peace_lets_the_player_choose_the_roll():
    c = contexto(paz_interior=True, dados=(10, 95, 20, 1))
    evento = sortear_evento(c, 1)
    assert (evento.decisao, evento.opcoes) == ("jogada", ["10", "95"])
    _, seguinte = resolver(c, 1, evento, "95")
    assert (seguinte.nome, c.bastiao.guardados[0].nome) == (
        "Tesouro", "Objetos de Arte de 25 PO!",
    )  # fmt: skip


def test_magic_treasure_asks_for_the_theme():
    c = contexto(dados=(95,))
    evento = sortear_evento(c, 1, 95)
    resolver(c, 1, evento, "Bélicos")
    assert c.bastiao.guardados[0].nome == "Bélicos — Incomuns!"


# API, sem os livros


@pytest.fixture
def dono(client):
    ficha = FichaDados(nivel=9).model_dump(mode="json")
    ficha["moedas"]["po"] = 1_000
    with Session(client.app.state.database.engine) as session:
        dono = Personagem(nome="Pato", ficha=ficha, estado=EstadoDados().model_dump(mode="json"))
        session.add(dono)
        session.commit()
        return dono.id


@pytest.fixture
def bastiao(client, dono):
    basicas = [{"nome": "Cozinha", "espaco": "Apertado"}, {"nome": "Quarto", "espaco": "Espaçoso"}]
    resposta = client.post(
        "/api/bastioes", json={"personagem_id": dono, "nome": "Lagoa", "basicas": basicas}
    )
    assert resposta.status_code == 201
    return resposta.json()


def test_one_bastion_for_each_character(client, dono, bastiao):
    novo = client.post("/api/bastioes", json={"personagem_id": dono, "nome": "Outra"})
    assert novo.status_code == 409
    assert (bastiao["total_de_especiais"], bastiao["nivel"]) == (4, 9)


def test_building_costs_money_and_takes_turns(client, bastiao):
    url = f"/api/bastioes/{bastiao['id']}"
    nova = {"nome": "Salão", "espaco": "Apertado", "construir": True}
    depois = client.post(f"{url}/instalacoes", json=nova).json()
    assert depois["moedas_pc"] == 500 * PO
    for _ in range(3):
        depois = client.post(f"{url}/turnos", json={}).json()
    assert [item["nome"] for item in depois["estado"]["instalacoes"]][-1] == "Salão"
    assert client.post(f"{url}/muralha", json={"quadrados": 3}).status_code == 409


def test_absence_rolls_an_event_and_blocks_the_next_turn_until_answered(client, bastiao):
    url = f"/api/bastioes/{bastiao['id']}"
    turno = {"modo": "ausente", "evento_d100": 77}
    depois = client.post(f"{url}/turnos", json=turno).json()
    assert (depois["evento_pendente"], depois["historico"][0]["ausente"]) == (True, True)
    assert client.post(f"{url}/turnos", json={}).status_code == 409
    resposta = f"{url}/turnos/{depois['historico'][0]['id']}/evento"
    assert client.post(resposta, json={"resposta": "talvez"}).status_code == 409
    depois = client.post(resposta, json={"resposta": "nao"}).json()
    assert depois["evento_pendente"] is False
    assert client.post(f"{url}/turnos", json={}).status_code == 200


def test_long_neglect_is_warned(client, bastiao):
    url = f"/api/bastioes/{bastiao['id']}/turnos"
    for _ in range(9):
        depois = client.post(url, json={"modo": "ausente", "evento_d100": 84}).json()
    assert any("abandonam" in aviso for aviso in depois["avisos"])
    depois = client.post(url, json={"modo": "zelar", "evento_d100": 84}).json()
    assert not any("abandonam" in aviso for aviso in depois["avisos"])


def test_stored_item_goes_to_the_owner(client, dono, bastiao):
    url = f"/api/bastioes/{bastiao['id']}"
    guardados = [{"id": "g", "nome": "Vela", "quantidade": 10, "chave": None, "notas": ""}]
    client.patch(url, json={"guardados": guardados})
    depois = client.post(f"{url}/guardados/g/reivindicar", json={"quantidade": 4}).json()
    assert depois["estado"]["guardados"][0]["quantidade"] == 6
    ficha = client.get(f"/api/personagens/{dono}").json()["ficha"]
    assert (ficha["inventario"][0]["nome"], ficha["inventario"][0]["quantidade"]) == ("Vela", 4)


def test_deleted_bastion_can_return(client, dono, bastiao):
    url = f"/api/bastioes/{bastiao['id']}"
    client.delete(url)
    assert client.get("/api/bastioes").json() == []
    assert client.patch(url, json={"nome": "X"}).status_code == 409
    assert client.post(f"{url}/restaurar").json()["excluido_em"] is None


# Itens próprios


def test_own_item_is_given_to_a_character(client, dono):
    novo = {"nome": "Bico de Ouro", "dados": {"raridade": "Raro", "sintonizacao": True}}
    item = client.post("/api/itens-magicos/proprios", json=novo).json()
    url = f"/api/itens-magicos/proprios/{item['id']}"
    ficha = client.post(f"{url}/entregar", json={"personagem_id": dono}).json()["ficha"]
    assert ficha["inventario"][0]["nome"] == "Bico de Ouro"
    assert "raro, requer sintonização" in ficha["inventario"][0]["notas"]
    client.delete(url)
    assert client.get("/api/itens-magicos/proprios").json() == []
    assert client.post(f"{url}/restaurar").status_code == 200


def test_long_book_keys_are_accepted(client, dono):
    """As chaves do livro passam de 40 letras. Sem o livro, a resposta é 404, e não 422."""
    chave = "dmg:instalacao_bastiao:um-nome-de-instalacao-bem-comprido"
    novo = {"personagem_id": dono, "nome": "Lagoa", "especiais": [chave]}
    assert client.post("/api/bastioes", json=novo).status_code == 404
    novo = {"nome": "Cópia", "dados": {}, "derivado_de": chave}
    assert client.post("/api/itens-magicos/proprios", json=novo).status_code == 404


def test_own_item_needs_a_real_source(client):
    novo = {"nome": "Cópia", "dados": {}, "derivado_de": "dmg:item_magico:pato"}
    assert client.post("/api/itens-magicos/proprios", json=novo).status_code == 404

import pytest

from app.rules_engine import batalha as motor
from app.rules_engine.encontro import avaliar
from app.rules_engine.tatica import lembretes
from tests.regras_ficticias import montar_catalogo
from tests.test_personagens import CRIACAO, URL, CatalogoFixo, editar

COMBATES = "/api/combates"
PATO = "phb:criatura:pato"

# Motor


def pessoa(id, **dados):
    base = {"id": id, "nome": id.title(), "lado": "grupo", "pv_maximo": 20, "pv_atual": 20,
            "classe_armadura": 15, "cai_inconsciente": True, "nivel": 1}  # fmt: skip
    return base | dados


def monstro(id, **dados):
    base = {"id": id, "nome": id.title(), "lado": "inimigos", "pv_maximo": 10, "pv_atual": 10,
            "classe_armadura": 12, "xp": 50}  # fmt: skip
    return base | dados


def lutar(*eventos, combatentes=None, iniciativa=None):
    combatentes = combatentes or [pessoa("ana"), monstro("rato"), monstro("sapo")]
    iniciativa = iniciativa or {"ana": 15, "rato": 10, "sapo": 5}
    inicio = [
        ("adicionar", {"combatentes": combatentes}),
        ("iniciativa", {"valores": iniciativa}),
        ("comecar", {}),
    ]
    return motor.refazer(inicio + list(eventos))


def dano(id, valor, tipo=None, metade=False, critico=False):
    alvos = [{"id": id, "metade": metade}]
    return "dano", {"alvos": alvos, "valor": valor, "tipo_dano": tipo, "critico": critico}


def efeito(id, nome="Tonto", **dados):
    return "efeito", {"ids": [id], "efeito": {"id": "e", "nome": nome, **dados}}


PASSAR = ("passar_turno", {})


def test_initiative_order_and_rounds():
    """p. 23"""
    b, _ = lutar()
    assert (b.ordem, b.vez, b.rodada) == (["ana", "rato", "sapo"], "ana", 1)
    b, _ = lutar(PASSAR, PASSAR, PASSAR)
    assert (b.vez, b.rodada) == ("ana", 2)


def test_only_ties_can_be_swapped():
    """p. 23: o mestre decide só os empates."""
    empate = {"ana": 10, "rato": 10, "sapo": 5}
    trocar = ("desempatar", {"id": "rato", "para": "antes"})
    b, _ = lutar(trocar, iniciativa=empate)
    assert b.ordem == ["rato", "ana", "sapo"]
    with pytest.raises(motor.EventoInvalido):
        lutar(trocar)


def test_monster_dies_at_zero_and_is_skipped():
    """p. 28"""
    b, feito = lutar(dano("rato", 10), PASSAR)
    assert b.achar("rato").morto and b.vez == "sapo"
    assert "Rato morreu." in feito[3].linhas


def test_monster_treated_as_character_falls_unconscious():
    """p. 28"""
    b, _ = lutar(dano("rato", 12), combatentes=[pessoa("ana"), monstro("rato",
                 cai_inconsciente=True), monstro("sapo")])  # fmt: skip
    assert not b.achar("rato").morto and b.achar("rato").pv_atual == 0


def test_damage_order_follows_the_book_example():
    """p. 28: 28 menos 5 é 23; a Resistência deixa 11; a Vulnerabilidade, 22."""
    alvo = monstro("rato", pv_maximo=50, pv_atual=50, resistencias=["Ígneo"],
                   vulnerabilidades=["Ígneo"])  # fmt: skip
    grupo = [pessoa("ana"), alvo, monstro("sapo", imunidades=["Ígneo"])]
    b, _ = lutar(dano("rato", 23, "Ígneo"), dano("sapo", 23, "Ígneo"), combatentes=grupo)
    assert b.achar("rato").pv_atual == 50 - 22
    assert b.achar("sapo").pv_atual == 10
    b, _ = lutar(dano("rato", 23, "Gélido", metade=True), combatentes=grupo)
    assert b.achar("rato").pv_atual == 50 - 11


@pytest.mark.parametrize(("valor", "cd"), [(4, 10), (23, 11), (90, 30)])
def test_concentration_check(valor, cd):
    """p. 364"""
    maga = pessoa("ana", pv_maximo=100, pv_atual=100, concentracao="Bolha")
    _, feito = lutar(dano("ana", valor), combatentes=[maga, monstro("rato"), monstro("sapo")])
    assert f"CD {cd} " in feito[-1].avisos[0]


def test_incapacitated_or_fallen_loses_concentration():
    """p. 364 e 369"""
    maga = [pessoa("ana", concentracao="Bolha"), monstro("rato"), monstro("sapo")]
    b, _ = lutar(efeito("ana", "Atordoado", chave="phb:condicao:atordoado"), combatentes=maga)
    assert b.achar("ana").concentracao is None
    b, _ = lutar(dano("ana", 20), combatentes=maga)
    assert b.achar("ana").concentracao is None and not b.achar("ana").morto


def test_death_saves():
    """p. 28-29"""

    def jogar(*dados):
        cair = dano("ana", 20)
        return lutar(cair, *(("salvaguarda_morte", {"id": "ana", "d20": d}) for d in dados))[0]

    assert jogar(10, 9).achar("ana").sucessos_morte == 1
    assert jogar(1, 5).achar("ana").morto
    assert jogar(5, 20).achar("ana").pv_atual == 1
    assert jogar(5, 20).achar("ana").falhas_morte == 0
    assert jogar(10, 12, 15).achar("ana").sucessos_morte == 3
    with pytest.raises(motor.EventoInvalido):
        jogar(10, 12, 15, 11)


def test_turn_start_warns_about_death_save():
    _, feito = lutar(dano("ana", 20), PASSAR, PASSAR, PASSAR)
    assert "Salvaguarda Contra a Morte" in feito[-1].avisos[0]


def test_reaction_returns_at_own_turn():
    """p. 374"""
    usar = ("gastar", {"id": "rato", "o_que": "reacao", "usada": True})
    assert lutar(usar)[0].achar("rato").reacao_usada
    assert not lutar(usar, PASSAR)[0].achar("rato").reacao_usada


def test_effect_duration():
    ate_o_inicio = efeito("rato", rodadas=1, momento="inicio", de="ana")
    b, _ = lutar(ate_o_inicio, PASSAR, PASSAR)
    assert b.achar("rato").efeitos
    b, feito = lutar(ate_o_inicio, PASSAR, PASSAR, PASSAR)
    assert not b.achar("rato").efeitos and "Rato: Tonto terminou." in feito[-1].linhas
    b, _ = lutar(efeito("ana", rodadas=1, momento="fim", de="ana"), PASSAR)
    assert not b.achar("ana").efeitos


def test_effect_expires_even_if_the_caster_died():
    preso = efeito("ana", rodadas=1, momento="inicio", de="rato")
    b, _ = lutar(preso, dano("rato", 10), PASSAR)
    assert b.vez == "sapo" and not b.achar("ana").efeitos


def test_same_condition_does_not_stack():
    """p. 29"""
    b, _ = lutar(efeito("rato"), efeito("rato", rodadas=3, de="ana"))
    assert [item.rodadas for item in b.achar("rato").efeitos] == [3]


def test_removing_the_current_combatant_passes_the_turn():
    b, _ = lutar(("remover", {"id": "ana"}))
    assert (b.vez, b.ordem) == ("rato", ["rato", "sapo"])


def test_nothing_happens_after_the_end():
    b, feito = lutar(dano("rato", 10), ("encerrar", {}))
    assert "XP das criaturas mortas: 50." in feito[-1].linhas
    with pytest.raises(motor.EventoInvalido):
        motor.aplicar(b, "passar_turno", {})


def test_invalid_event_keeps_the_original():
    b, _ = lutar()
    antes = motor.deepcopy(b)
    with pytest.raises(motor.EventoInvalido):
        motor.aplicar(b, "cura", {"ids": ["ana", "ninguem"], "valor": 3})
    assert b == antes


# Encontros


def test_book_examples():
    """Livro do Mestre, p. 115: os três exemplos."""
    um = avaliar([1] * 4, [("1", 200)])
    assert (um.baixa, um.classificacao) == (200, "Baixa")
    dois = avaliar([3] * 5, [("", 450)] * 2 + [("", 25)] * 9)
    assert (dois.moderada, dois.xp, dois.classificacao) == (1_125, 1_125, "Moderada")
    tres = avaliar([15] * 6, [("", 18_000)] * 2 + [("", 5_000)] * 2)
    assert (tres.alta, tres.xp, tres.classificacao) == (46_800, 46_000, "Alta")


def test_encounter_alerts():
    """Livro do Mestre, p. 115"""
    assert avaliar([1], [("1", 200)]).classificacao == "Acima da alta"
    assert avaliar([], [("1", 200)]).classificacao is None
    assert len(avaliar([1], [("0", 10)] * 3).alertas) == 2
    assert avaliar([1], [("", 0)]).alertas == ["Criaturas sem XP informado: 1. "
                                               "Elas não entram na conta."]  # fmt: skip


# API


@pytest.fixture
def api(client):
    client.app.state.catalogo = CatalogoFixo()
    return client


@pytest.fixture
def broa(api):
    criado = api.post(URL, json={"nome": "Broa"}).json()
    return editar(api, criado["id"], ficha=CRIACAO)["id"]


@pytest.fixture
def combate(api, broa):
    id = api.post(COMBATES, json={"nome": "Lagoa"}).json()["id"]
    agir(api, id, "adicionar", personagens=[broa], criaturas=[{"chave": PATO, "quantidade": 3}])
    return id


def agir(api, id, tipo, status=200, /, **dados):
    resposta = api.post(f"{COMBATES}/{id}/eventos", json={"tipo": tipo, **dados})
    assert resposta.status_code == status, resposta.text
    return resposta.json()


def comecar(api, id):
    todos = api.get(f"{COMBATES}/{id}").json()["batalha"]["combatentes"]
    valores = {item["id"]: 20 - indice for indice, item in enumerate(todos)}
    agir(api, id, "iniciativa", valores=valores)
    agir(api, id, "comecar")
    return [item["id"] for item in todos]


def test_book_creatures(api):
    lista = api.get("/api/criaturas").json()
    (pato,) = [item for item in lista if item["ref"]]
    assert pato["dados"]["pv_maximo"] == 7 and pato["dados"]["bonus_iniciativa"] == 2
    assert pato["dados"]["imunidades"] == ["Venenoso", "Envenenado"]


def test_own_creatures(api, combate):
    criada = api.post("/api/criaturas", json={"nome": "Lesma", "pv_maximo": 4}).json()
    rota = f"/api/criaturas/{criada['chave']}"
    agir(api, combate, "adicionar", criaturas=[{"chave": criada["chave"]}])
    api.put(rota, json={"nome": "Lesma", "pv_maximo": 9})
    lesma = api.get(f"{COMBATES}/{combate}").json()["batalha"]["combatentes"][-1]
    assert lesma["pv_maximo"] == 4, "o combate guarda uma cópia"
    assert api.delete(rota).json()["excluido_em"]
    assert api.put(rota, json={"nome": "X", "pv_maximo": 9}).status_code == 409
    assert api.post(f"{rota}/restaurar").json()["excluido_em"] is None


def test_names_keep_counting(api, combate):
    agora = agir(api, combate, "adicionar", criaturas=[{"chave": PATO}])
    nomes = [item["nome"] for item in agora["batalha"]["combatentes"]]
    assert nomes == ["Broa", "Pato Bravo 1", "Pato Bravo 2", "Pato Bravo 3", "Pato Bravo 4"]
    assert agora["dificuldade"]["xp"] == 200


def test_character_joins_once(api, broa, combate):
    agir(api, combate, "adicionar", 409, personagens=[broa])


def test_damage_reaches_the_sheet_and_comes_back(api, broa, combate):
    heroi = comecar(api, combate)[0]
    ficha = lambda: api.get(f"{URL}/{broa}").json()["estado"]  # noqa: E731
    agir(api, combate, "dano", alvos=[{"id": heroi}], valor=5)
    agir(api, combate, "efeito", ids=[heroi],
         efeito={"nome": "Caído", "chave": "phb:condicao:caido"})  # fmt: skip
    assert (ficha()["pv_atual"], ficha()["condicoes"]) == (12, ["phb:condicao:caido"])
    api.post(f"{COMBATES}/{combate}/desfazer")
    api.post(f"{COMBATES}/{combate}/desfazer")
    assert (ficha()["pv_atual"], ficha()["condicoes"]) == (17, [])
    refeito = api.post(f"{COMBATES}/{combate}/refazer").json()
    assert ficha()["pv_atual"] == 12 and refeito["pode_refazer"]


def test_sheet_changes_reach_the_combat(api, broa, combate):
    comecar(api, combate)
    api.post(f"{URL}/{broa}/pv", json={"tipo": "dano", "valor": 4})
    editar(api, broa, estado={"condicoes": ["phb:condicao:caido"]})
    heroi = api.get(f"{COMBATES}/{combate}").json()["batalha"]["combatentes"][0]
    assert heroi["pv_atual"] == 13 and heroi["efeitos"][0]["nome"] == "Caído"
    agora = agir(api, combate, "passar_turno")
    assert "Broa: a ficha mudou fora do combate." in agora["historico"][-2]["linhas"]


def test_new_numbers_do_not_block_undo_or_redo(api, broa, combate):
    alvo = comecar(api, combate)[1]
    pv = lambda dados: dados["batalha"]["combatentes"][1]["pv_atual"]  # noqa: E731
    agir(api, combate, "dano", alvos=[{"id": alvo}], valor=1)
    ajuste = {"alvo": "ca", "valor": 2, "motivo": "teste"}
    editar(api, broa, ficha={"ajustes": [ajuste]})
    agir(api, combate, "dano", alvos=[{"id": alvo}], valor=2)
    voltar = lambda: api.post(f"{COMBATES}/{combate}/desfazer").json()  # noqa: E731
    refazer = lambda: api.post(f"{COMBATES}/{combate}/refazer").json()  # noqa: E731
    assert [pv(voltar()), pv(voltar())] == [6, 7]
    assert [pv(refazer()), pv(refazer())] == [6, 4]


def test_ended_combat_leaves_the_sheet_alone(api, broa, combate):
    comecar(api, combate)
    agir(api, combate, "encerrar")
    api.post(f"{URL}/{broa}/pv", json={"tipo": "dano", "valor": 4})
    heroi = api.get(f"{COMBATES}/{combate}").json()["batalha"]["combatentes"][0]
    assert heroi["pv_atual"] == 17


def test_character_numbers_belong_to_the_sheet(api, combate):
    heroi, pato, *_ = comecar(api, combate)
    agir(api, combate, "editar", 409, id=heroi, campos={"pv_maximo": 99})
    agir(api, combate, "editar", id=heroi, campos={"notas": "Segura a ponte"})
    agora = agir(api, combate, "editar", id=pato, campos={"pv_maximo": 3})
    assert agora["batalha"]["combatentes"][1]["pv_atual"] == 3


def test_new_action_discards_the_redo_queue(api, combate):
    comecar(api, combate)
    agir(api, combate, "passar_turno")
    api.post(f"{COMBATES}/{combate}/desfazer")
    agora = agir(api, combate, "anotar", texto="Começou a chover.")
    assert not agora["pode_refazer"]
    assert api.post(f"{COMBATES}/{combate}/refazer").status_code == 409


def test_trash(api, combate):
    api.delete(f"{COMBATES}/{combate}")
    assert api.get(COMBATES).json() == []
    agir(api, combate, "passar_turno", 409)
    api.post(f"{COMBATES}/{combate}/restaurar")
    assert len(api.get(COMBATES).json()) == 1


def test_big_combat_every_event_undone_and_redone(api):
    """Roteiro, Fase 4: 6 personagens, 12 criaturas independentes, desfazer e refazer tudo."""
    grupo = []
    for numero in range(6):
        criado = api.post(URL, json={"nome": f"Herói {numero}"}).json()
        grupo.append(editar(api, criado["id"], ficha=CRIACAO)["id"])
    id = api.post(COMBATES, json={"nome": "Grande"}).json()["id"]
    agir(api, id, "adicionar", personagens=grupo, criaturas=[{"chave": PATO, "quantidade": 11}],
         avulsos=[{"dados": {"nome": "Ganso", "pv_maximo": 30,
                             "contadores": [{"nome": "Sopro", "total": 1}]}}])  # fmt: skip
    ids = comecar(api, id)
    a, b, pato, outro, ganso = ids[0], ids[1], ids[6], ids[7], ids[-1]
    condicao = {"nome": "Caído", "chave": "phb:condicao:caido", "rodadas": 2, "de": a}
    com_efeito = agir(api, id, "efeito", ids=[pato, b], efeito=condicao)
    efeito_id = com_efeito["batalha"]["combatentes"][6]["efeitos"][0]["id"]
    for tipo, dados in [
        ("dano", {"alvos": [{"id": pato}, {"id": a}], "valor": 6}),
        ("cura", {"ids": [a], "valor": 3}),
        ("temporarios", {"ids": [a, outro], "valor": 5}),
        ("tirar_efeito", {"id": pato, "efeito_id": efeito_id}),
        ("exaustao", {"id": b, "nivel": 2}),
        ("concentracao", {"id": b, "em": "Bolha"}),
        ("gastar", {"id": pato, "o_que": "reacao"}),
        ("contador", {"id": ganso, "nome": "Sopro", "gasto": 1}),
        ("dano", {"alvos": [{"id": b}], "valor": 20}),
        ("salvaguarda_morte", {"id": b, "d20": 12}),
        ("estabilizar", {"id": b}),
        ("vida", {"id": outro, "morto": True}),
        ("editar", {"id": ganso, "campos": {"nome": "Gansão"}}),
        ("anotar", {"texto": "Chove."}),
        ("passar_turno", {}),
        ("remover", {"id": ganso}),
        ("encerrar", {}),
    ]:
        agir(api, id, tipo, **dados)
    fim = api.get(f"{COMBATES}/{id}").json()
    assert fim["batalha"]["combatentes"][8]["pv_atual"] == 7, "os outros patos não mudaram"
    fichas = [api.get(f"{URL}/{item}").json()["estado"] for item in grupo]

    estados = [fim]
    while estados[-1]["pode_desfazer"]:
        estados.append(api.post(f"{COMBATES}/{id}/desfazer").json())
    assert estados[-1]["batalha"]["combatentes"] == []
    assert all(api.get(f"{URL}/{item}").json()["estado"]["pv_atual"] == 17 for item in grupo)
    for esperado in reversed(estados[:-1]):
        assert api.post(f"{COMBATES}/{id}/refazer").json()["batalha"] == esperado["batalha"]
    assert [api.get(f"{URL}/{item}").json()["estado"] for item in grupo] == fichas


def test_engine_handles_every_event_the_api_accepts():
    from app.schemas.combate import EventoNovo

    tipos = {
        item.model_fields["tipo"].annotation.__args__[0] for item in EventoNovo.__args__[0].__args__
    }
    assert tipos | {"ficha"} == set(motor._TRATADORES)


def test_fixture_condition_names():
    assert montar_catalogo().nome("phb:condicao:caido") == "Caído"


# Lembretes do turno


def lembrar(id, *eventos, **mudancas):
    b, _ = lutar(*eventos)
    for alvo, campos in mudancas.items():
        for nome, valor in campos.items():
            setattr(b.achar(alvo), nome, valor)
    return [(item.texto, item.ref.pagina) for item in lembretes(b, id)]


def condicao(id, nome, titulo):
    return efeito(id, titulo, chave=f"phb:condicao:{nome}")


def test_reminders_of_own_state():
    """p. 361-370"""
    assert lembrar("ana") == []
    caida = condicao("ana", "caido", "Caído")
    assert lembrar("ana", caida) == [
        ("Caído: ataca com Desvantagem; levantar-se gasta metade do Deslocamento.", 364)
    ]
    presa = lembrar("ana", caida, condicao("ana", "contido", "Contido"), ana={"pv_atual": 1})
    assert "não consegue se levantar enquanto estiver Contido" in presa[0][0]
    assert presa[1:] == [("Contido: ataca com Desvantagem.", 365)], "sem Deslocamento não Esquiva"
    assert [pagina for _, pagina in lembrar("ana", ana={"pv_atual": 10})] == [368]
    assert lembrar("ana", ana={"pv_atual": 11}) == []
    assert lembrar("ana", ana={"concentracao": "Bolha"}) == [
        ("Começar outra magia de Concentração encerra Bolha.", 365)
    ]
    assert [p for _, p in lembrar("ana", caida, condicao("ana", "atordoado", "Atordoado"))] == [369]


def test_recharge_reminder():
    """Livro dos Monstros, p. 9 (Uso Limitado)"""
    usos = [
        motor.Contador("Bafo (recarga 5–6)", 1, gasto=1),
        motor.Contador("Pulo (recarga 6)", 1, gasto=1),
        motor.Contador("Ronco (recarga 4–6)", 1),
        motor.Contador("Truque", 2, gasto=1),
    ]
    assert lembrar("rato", rato={"contadores": usos}) == [
        ("Bafo: jogue 1d6 no início do turno. Com 5 a 6, volta a ter o uso.", 9),
        ("Pulo: jogue 1d6 no início do turno. Com 6, volta a ter o uso.", 9),
    ]


def test_reminders_about_others():
    """p. 29, 364-377"""
    acoes = [motor.Acao("Mordida", "4 (1d6) Perfurante e 2 ígneo")]
    achados = lembrar(
        "rato",
        condicao("ana", "paralisado", "Paralisado"),
        rato={"acoes": acoes},
        ana={"concentracao": "Bolha", "vulnerabilidades": ["Ígneo", "Gélido"],
             "resistencias": ["Perfurante"], "imunidades": ["Venenoso"]},
        sapo={"pv_atual": 0, "falhas_morte": 1},
    )  # fmt: skip
    assert [pagina for _, pagina in achados] == [29, 372, 365, 377, 374]
    assert "Sapo está morrendo (1 de 3 falhas)" in achados[0][0]
    assert achados[1][0].endswith("Vantagem, e o acerto a até 1,5 m é Crítico.")
    assert achados[3][0] == "Ana sofre o dobro do dano Ígneo."
    estavel = lembrar("rato", sapo={"pv_atual": 0, "sucessos_morte": 3})
    assert estavel == [] and lembrar("sapo", sapo={"morto": True}) == []


def test_reminders_reach_the_screen(api):
    id = api.post(COMBATES, json={"nome": "Lagoa"}).json()["id"]
    avulsos = [
        {"dados": {"nome": nome, "pv_maximo": 10}, "lado": lado}
        for nome, lado in (("Rato", "grupo"), ("Gato", "inimigos"))
    ]
    agir(api, id, "adicionar", avulsos=avulsos)
    combate = api.get(f"{COMBATES}/{id}").json()
    gato = combate["batalha"]["combatentes"][1]["id"]
    assert combate["lembretes"] == {}
    combate = agir(api, id, "concentracao", id=gato, em="Bolha")
    assert len(combate["lembretes"]) == 2

"""Regras do motor com um catálogo inventado. As páginas são do Livro do Jogador 2024."""

from dataclasses import replace

import pytest

from app.rules_engine import estado as jogo
from app.rules_engine.base import ATRIBUTOS, bonus_proficiencia, modificador
from app.rules_engine.equipamento import ler_pacote, pacote_inicial, peso_kg, separar_pacotes
from app.rules_engine.ficha import calcular, montar
from app.rules_engine.tipos import Ajuste, Estado, Ficha, Item, OutraClasse
from tests.regras_ficticias import montar_catalogo

CATALOGO = montar_catalogo()
PADRAO = dict(zip(ATRIBUTOS, (15, 14, 13, 12, 10, 8), strict=True))
BASE = Ficha(
    classe="phb:classe:barbaro",
    especie="phb:especie:anao",
    antecedente="phb:antecedente:padeiro",
    atributos=PADRAO,
    escolhas={"antecedente.atributos": ["Força+2,Constituição+1"]},
    equipamento_recebido=True,
)


def ficha(**mudancas):
    escolhas = BASE.escolhas | mudancas.pop("escolhas", {})
    return replace(BASE, escolhas=escolhas, **mudancas)


def calc(**mudancas):
    return calcular(ficha(**mudancas), CATALOGO)


def item(sufixo, equipado=True, quantidade=1):
    chave = f"phb:equipamento:{sufixo}"
    return Item(sufixo, sufixo, chave, quantidade, equipado)


def atributo(calculo, nome):
    return next(linha for linha in calculo.atributos if linha.nome == nome)


def pericia(calculo, nome):
    return next(linha for linha in calculo.pericias if linha.nome == nome)


def escolha(calculo, id):
    return next(linha for linha in calculo.escolhas if linha.id == id)


def opcao(calculo, id, valor):
    return next(linha for linha in escolha(calculo, id).opcoes if linha.valor == valor)


def ataque(calculo, sufixo):
    return next(linha for linha in calculo.ataques if linha.id.endswith(sufixo))


# Números básicos


@pytest.mark.parametrize(("valor", "esperado"), [(1, -5), (8, -1), (10, 0), (15, 2), (30, 10)])
def test_ability_modifier_p10(valor, esperado):
    assert modificador(valor) == esperado


@pytest.mark.parametrize(("nivel", "bonus"), [(1, 2), (4, 2), (5, 3), (9, 4), (13, 5), (17, 6)])
def test_proficiency_bonus_p13(nivel, bonus):
    assert bonus_proficiencia(nivel) == bonus


def test_background_raises_ability_scores_p38():
    calculo = calc()
    assert atributo(calculo, "Força").valor.valor == 17
    assert [p.nome for p in atributo(calculo, "Força").valor.parcelas] == [
        "Valor inicial",
        "Padeiro",
    ]


def test_save_and_skill_add_proficiency_p40():
    calculo = calc(escolhas={"classe.pericias": ["Atletismo", "Religião"]})
    assert atributo(calculo, "Força").salvaguarda.valor == 3 + 2
    assert atributo(calculo, "Destreza").salvaguarda.valor == 2
    assert pericia(calculo, "Atletismo").total.valor == 3 + 2
    assert pericia(calculo, "Acrobacia").total.valor == 2
    assert calculo.percepcao_passiva.valor == 10 + 0 + 2


def test_every_number_adds_up():
    calculo = calc(nivel=8, inventario=[item("peitoral"), item("escudo")])
    numeros = [calculo.pontos_vida, calculo.classe_armadura, calculo.deslocamento]
    numeros += [linha.salvaguarda for linha in calculo.atributos]
    numeros += [linha.total for linha in calculo.pericias]
    for numero in numeros:
        assert numero.valor == sum(parcela.valor for parcela in numero.parcelas)


# Pontos de Vida: p. 40 e 42


def test_hit_points_with_fixed_value():
    calculo = calc(nivel=3)
    # d12 cheio, 7 por nível, Constituição +2, Tenacidade Anã 1 e Vigoroso 2 por nível.
    assert calculo.pontos_vida.valor == 12 + 7 * 2 + 2 * 3 + 3 + 6


def test_hit_points_use_rolled_dice():
    assert (
        calc(nivel=2).pontos_vida.valor - calc(nivel=2, pv_rolados={"2": 1}).pontos_vida.valor == 6
    )


def test_each_level_gives_at_least_one_hit_point():
    fraco = PADRAO | {"Constituição": 1, "Destreza": 13}
    calculo = calc(
        classe="phb:classe:mago", nivel=2, atributos=fraco, pv_rolados={"2": 1},
        escolhas={"antecedente.atributos": []},
    )  # fmt: skip
    # Nível 1: 6 − 5. Nível 2: 1 − 5, que conta como 1. Mais Tenacidade Anã e Vigoroso.
    assert calculo.pontos_vida.valor == 1 + 1 + 2 + 4


# Classe de Armadura e deslocamento


def test_unarmored_defense_uses_best_formula():
    calculo = calc()
    assert calculo.classe_armadura.valor == 10 + 2 + 2
    assert calc(inventario=[item("escudo")]).classe_armadura.valor == 16


def test_monk_defense_needs_free_hands():
    sabio = PADRAO | {"Sabedoria": 15, "Força": 10}
    livre = calc(classe="phb:classe:monge", atributos=sabio)
    assert livre.classe_armadura.valor == 10 + 2 + 2
    # Com escudo, perde a fórmula e, sem treinamento, também não ganha o escudo.
    assert calc(
        classe="phb:classe:monge", atributos=sabio, inventario=[item("escudo")]
    ).classe_armadura.valor == 12  # fmt: skip


def test_medium_armor_limits_dexterity_p219():
    agil = PADRAO | {"Destreza": 18}
    calculo = calc(atributos=agil, inventario=[item("peitoral")])
    assert calculo.classe_armadura.valor == 16
    assert calc(atributos=agil, inventario=[item("lona")]).classe_armadura.valor == 15


def test_heavy_armor_without_strength_or_training_p219():
    fraco = PADRAO | {"Força": 10}
    calculo = calc(atributos=fraco, inventario=[item("chapa")])
    assert calculo.classe_armadura.valor == 18
    assert calculo.deslocamento.valor == 6
    assert any("não pode conjurar" in aviso for aviso in calculo.alertas)
    assert any("Furtividade" in aviso for aviso in calculo.alertas)


def test_fast_movement_stops_with_heavy_armor():
    assert calc(nivel=5).deslocamento.valor == 12
    assert calc(nivel=5, inventario=[item("chapa")]).deslocamento.valor == 9


def test_exhaustion_reduces_speed_p368():
    assert calcular(ficha(), CATALOGO, exaustao=2).deslocamento.valor == 6


# Ataques: p. 40, 213 e 214


def test_attack_ability_depends_on_the_weapon():
    destro = PADRAO | {"Força": 8, "Destreza": 16}
    armas = [item("florete"), item("bastao"), item("estilingue")]
    calculo = calc(atributos=destro, inventario=armas)
    assert ataque(calculo, "florete").bonus.valor == 3 + 2
    assert ataque(calculo, "bastao").bonus.valor == 0 + 2
    assert ataque(calculo, "estilingue").bonus.valor == 3 + 2
    assert ataque(calculo, "estilingue").alcance == "9/36 m"
    assert "Com as duas mãos: 1d10." in ataque(calculo, "bastao").notas


def test_attack_without_proficiency():
    calculo = calc(classe="phb:classe:mago", inventario=[item("bastao")])
    assert ataque(calculo, "bastao").bonus.valor == 3


def test_heavy_weapon_needs_strength_p214():
    fraco = PADRAO | {"Força": 10}
    assert any("Pesada" in n for n in ataque(calc(atributos=fraco, inventario=[item("tronco")]),
                                             "tronco").notas)  # fmt: skip
    assert not ataque(calc(inventario=[item("tronco")]), "tronco").notas


def test_martial_arts_replace_die_and_ability():
    destro = PADRAO | {"Destreza": 16, "Força": 8}
    calculo = calc(
        classe="phb:classe:monge", atributos=destro, nivel=5, inventario=[item("porrete")]
    )
    for nome in ("porrete", "desarmado"):
        golpe = ataque(calculo, nome)
        assert (golpe.dano, golpe.bonus_dano.valor, golpe.bonus.valor) == ("1d8", 3, 6)
    vestido = calc(classe="phb:classe:monge", atributos=destro, inventario=[item("lona")])
    assert ataque(vestido, "desarmado").dano == "1"


# Escolhas


def test_skill_from_background_is_not_offered_again():
    calculo = calc(escolhas={"classe.pericias": ["Percepção"]})
    percepcao = opcao(calculo, "classe.pericias", "Percepção")
    assert not percepcao.disponivel
    assert percepcao.motivo == "Você já tem esta perícia por Padeiro."
    assert escolha(calculo, "classe.pericias").problemas


def test_too_many_choices_are_reported():
    calculo = calc(nivel=4, escolhas={
        "nivel.4.talento": ["phb:talento:forcudo", "phb:talento:aumento-no-valor-de-atributo"]
    })  # fmt: skip
    assert "limite é 1" in escolha(calculo, "nivel.4.talento").problemas[0]


def test_feat_prerequisites_explain_what_is_missing():
    calculo = calc(nivel=4, atributos=PADRAO | {"Força": 8, "Carisma": 15})
    forcudo = opcao(calculo, "nivel.4.talento", "phb:talento:forcudo")
    assert forcudo.motivo == "Requer Força 13 (você tem Força 10)."
    dadiva = opcao(calculo, "nivel.4.talento", "phb:talento:dadiva-de-teste")
    assert "nível 19" in dadiva.motivo


def test_ability_increase_stops_at_twenty():
    aumento = {
        "nivel.4.talento": ["phb:talento:aumento-no-valor-de-atributo"],
        "nivel.4.talento.atributo": ["Força", "Força"],
        "nivel.8.talento": ["phb:talento:aumento-no-valor-de-atributo"],
        "nivel.8.talento.atributo": ["Força", "Força"],
    }
    assert atributo(calc(nivel=4, escolhas=aumento), "Força").valor.valor == 19
    assert atributo(calc(nivel=8, escolhas=aumento), "Força").valor.valor == 20


def test_choice_without_options_is_not_pending():
    cheio = calc(nivel=4, atributos=dict.fromkeys(ATRIBUTOS, 20), escolhas={
        "nivel.4.talento": ["phb:talento:aumento-no-valor-de-atributo"]
    })  # fmt: skip
    assert escolha(cheio, "nivel.4.talento.atributo").opcional
    assert not any("Aumento" in p.texto for p in cheio.pendencias)


def test_primal_champion_goes_past_twenty():
    assert atributo(calc(nivel=20), "Força").valor.valor == 21


def test_future_level_choices_wait_for_the_level():
    futuro = {"nivel.4.talento": ["phb:talento:forcudo"]}
    assert atributo(calc(nivel=3, escolhas=futuro), "Força").valor.valor == 17
    assert atributo(calc(nivel=4, escolhas=futuro), "Força").valor.valor == 18


def test_subclass_must_belong_to_the_class():
    trilha = "phb:subclasse:trilha-de-teste"
    assert calc(nivel=3, subclasse=trilha).classes[0].subclasse == "Trilha de Teste"
    assert calc(nivel=2, subclasse=trilha).classes[0].subclasse is None
    errado = calc(nivel=3, subclasse=trilha, classe="phb:classe:mago")
    assert any("não é uma subclasse" in p.texto for p in errado.pendencias)


@pytest.mark.parametrize(
    ("metodo", "valores", "aviso"),
    [
        ("padrao", (15, 15, 13, 12, 10, 8), "conjunto padrão"),
        ("pontos", (15, 15, 15, 10, 8, 8), "Você gastou 29"),
        ("pontos", (8, 8, 8, 8, 8, 8), "Ainda há 27"),
        ("pontos", (16, 8, 8, 8, 8, 8), "de 8 a 15"),
        ("rolagem", (18, 8, 8, 8, 8, 8), "resultados jogados"),
    ],
)
def test_ability_score_methods_p38(metodo, valores, aviso):
    atributos = dict(zip(ATRIBUTOS, valores, strict=True))
    calculo = calc(metodo_atributos=metodo, atributos=atributos)
    assert any(aviso in p.texto for p in calculo.pendencias if p.etapa == "atributos")


# Recursos, magias e ajustes


def test_resources_come_from_table_and_text():
    calculo = calc(nivel=6, subclasse="phb:subclasse:trilha-de-teste")
    recursos = {r.nome: (r.maximo, r.recarga) for r in calculo.recursos}
    assert recursos == {
        "Fúria": (3, "curto_um"),
        "Grito": (3, "longo"),
        "Sussurro": (1, "curto"),
    }


def test_wizard_prepares_only_from_the_spellbook():
    livro = [f"phb:magia:{nome}" for nome in ("bolha", "neblina-doce", "espelho-falso")]
    calculo = calc(classe="phb:classe:mago", escolhas={
        "magias.grimorio": [*livro, "phb:magia:reza-forte"],
        "magias.preparadas": ["phb:magia:bolha", "phb:magia:sopa-eterna"],
    })  # fmt: skip
    assert "lista de Mago" in escolha(calculo, "magias.grimorio").problemas[0]
    assert "não está no seu livro" in escolha(calculo, "magias.preparadas").problemas[0]
    preparo = {m.nome: m.preparo for m in calculo.magias}
    assert preparo == {
        "Bolha": "escolhida",
        "Neblina Doce": "grimorio",
        "Espelho Falso": "grimorio",
    }


def test_spell_save_and_slots_p40():
    calculo = calc(classe="phb:classe:mago", nivel=3, atributos=PADRAO | {"Inteligência": 16})
    assert (calculo.conjuracoes[0].cd.valor, calculo.conjuracoes[0].ataque.valor) == (13, 5)
    assert [(e.circulo, e.total) for e in calculo.espacos] == [(1, 2), (2, 2)]


def test_manual_adjustments_keep_their_reason():
    calculo = calc(ajustes=[Ajuste("ca", 1, "Anel do mestre"), Ajuste("atributo:Constituição", 2)])
    assert calculo.classe_armadura.valor == 10 + 2 + 3 + 1
    assert calculo.classe_armadura.parcelas[-1].nome == "Anel do mestre"


def test_empty_sheet_only_has_pending_items():
    calculo = calcular(Ficha(), CATALOGO)
    assert {p.etapa for p in calculo.pendencias} >= {
        "classe",
        "especie",
        "antecedente",
        "atributos",
    }
    assert calculo.pontos_vida.valor == 0


# Equipamento inicial e peso


def test_starting_package():
    montagem = montar(
        ficha(escolhas={"classe.equipamento": ["A"], "antecedente.equipamento": ["A"]}), CATALOGO
    )
    pacote = pacote_inicial(montagem)
    assert [(i.nome, i.quantidade, i.chave is not None) for i in pacote.itens] == [
        ("Porrete", 2, True), ("Peitoral", 1, True), ("Pá de Forno", 1, True),
        ("Farinha", 1, False),
    ]  # fmt: skip
    assert pacote.moedas_po == 13


def test_package_text_without_first_letter():
    pacotes = separar_pacotes("Escolha A ou B: Escudo e 7 PO; ou (B) 1.110 PO.")
    assert pacotes == {"A": "Escudo e 7 PO", "B": "1.110 PO"}
    assert ler_pacote(pacotes["B"], CATALOGO, None).moedas_po == 1110


def test_ammunition_weight_is_per_unit():
    assert peso_kg(CATALOGO.por_nome("equipamento", "Bolinhas")) == 0.1


# Jogo: p. 28, 29, 365 e 366


def test_damage_uses_temporary_hit_points_first():
    estado = jogo.sofrer_dano(Estado(pv_temporarios=5), 20, 7)
    assert (estado.pv_temporarios, estado.pv_atual) == (0, 18)


def test_massive_damage_kills():
    # Exemplo do livro: 12 PV máximos, 6 atuais, 18 de dano.
    assert jogo.sofrer_dano(Estado(pv_atual=6), 12, 18).morto
    assert not jogo.sofrer_dano(Estado(pv_atual=6), 12, 17).morto


def test_damage_at_zero_counts_as_failures():
    caido = Estado(pv_atual=0, concentracao=None)
    assert jogo.sofrer_dano(caido, 12, 1).falhas_morte == 1
    # p. 28: o Acerto Crítico dobra o dano, e chegar ao PV máximo mata.
    assert jogo.sofrer_dano(caido, 12, 1, critico=True).falhas_morte == 1
    assert jogo.sofrer_dano(caido, 12, 6, critico=True).morto
    assert jogo.sofrer_dano(replace(caido, falhas_morte=2), 12, 1).morto
    assert jogo.sofrer_dano(caido, 12, 12).morto


def test_falling_ends_concentration_and_healing_clears_death_saves():
    estado = jogo.sofrer_dano(Estado(pv_atual=5, concentracao="Bolha"), 12, 6)
    assert estado.concentracao is None
    curado = jogo.curar(replace(estado, falhas_morte=2, sucessos_morte=1), 12, 30)
    assert (curado.pv_atual, curado.falhas_morte, curado.sucessos_morte) == (12, 0, 0)


def test_temporary_hit_points_do_not_stack():
    assert jogo.receber_temporarios(Estado(pv_temporarios=10), 12).pv_temporarios == 12
    assert jogo.receber_temporarios(Estado(pv_temporarios=10), 8).pv_temporarios == 10


def test_short_rest_spends_hit_dice():
    calculo = calc(nivel=3)
    estado = Estado(pv_atual=5, recursos_gastos={"Fúria": 2})
    depois = jogo.descanso_curto(estado, calculo, [(12, 4), (12, 1)])
    assert depois.pv_atual == 5 + (4 + 2) + (1 + 2)
    assert depois.dados_vida_gastos == {"12": 2}
    assert depois.recursos_gastos == {"Fúria": 1}
    with pytest.raises(jogo.DescansoInvalido):
        jogo.descanso_curto(depois, calculo, [(12, 1), (12, 1)])
    with pytest.raises(jogo.DescansoInvalido):
        jogo.descanso_curto(estado, calculo, [(12, 13)])
    with pytest.raises(jogo.DescansoInvalido):
        jogo.descanso_curto(estado, calculo, [(8, 1)])


def test_long_rest_restores_everything_and_one_exhaustion():
    estado = Estado(
        pv_atual=1, pv_temporarios=3, dados_vida_gastos={"12": 2}, espacos_gastos={"1": 2},
        recursos_gastos={"Fúria": 3}, exaustao=2,
    )  # fmt: skip
    assert jogo.descanso_longo(estado, calc(nivel=3)) == Estado(exaustao=1)
    with pytest.raises(jogo.DescansoInvalido):
        jogo.descanso_longo(Estado(pv_atual=0), calc())


def test_state_is_limited_by_the_current_sheet():
    calculo = calc(classe="phb:classe:mago")
    gastos = {"6": 7, "12": 1}
    estado = Estado(pv_atual=500, espacos_gastos={"1": 9, "5": 1}, dados_vida_gastos=gastos)
    ajustado = jogo.ajustar(estado, calculo)
    assert ajustado.pv_atual == calculo.pontos_vida.valor
    assert ajustado.espacos_gastos == {"1": 2}
    assert ajustado.dados_vida_gastos == {"6": 1}


# Multiclasse: p. 44-45


def com_mago(*niveis, nivel=None, **mudancas):
    mago = OutraClasse("phb:classe:mago", None, list(niveis))
    return calc(nivel=nivel or max(niveis), outras_classes=[mago], **mudancas)


def test_multiclass_keeps_each_class_level():
    calculo = com_mago(2, 4, nivel=5)
    assert [(i.nome, i.nivel) for i in calculo.classes] == [("Bárbaro", 3), ("Mago", 2)]
    assert calculo.bonus_proficiencia.valor == 3
    # O XP segue o nível total.
    assert calculo.xp_minimo == 6500
    # Recuperação Arcana é do nível 1 de Mago; Movimento Rápido, do 5 de Bárbaro.
    nomes = {item.nome for item in calculo.caracteristicas}
    assert "Recuperação Arcana" in nomes
    assert "Movimento Rápido" not in nomes


def test_multiclass_hit_points_and_hit_dice():
    calculo = com_mago(2, 3, nivel=4, pv_rolados={"3": 6})
    # d12 cheio, 7 do nível 4 de Bárbaro, 4 fixo e 6 jogado de Mago.
    vigoroso_e_anao = 2 * 4 + 4
    assert calculo.pontos_vida.valor == 12 + 7 + 4 + 6 + 2 * 4 + vigoroso_e_anao
    assert [(i.lados, i.total) for i in calculo.dados_vida] == [(12, 2), (6, 2)]
    # Um resultado maior que o dado da classe não vale mais que o dado.
    assert com_mago(2, pv_rolados={"2": 12}).pontos_vida.valor == 12 + 6 + 2 * 2 + 6
    estado = jogo.descanso_curto(Estado(pv_atual=1), calculo, [(12, 5), (6, 5)])
    assert estado.dados_vida_gastos == {"12": 1, "6": 1}
    with pytest.raises(jogo.DescansoInvalido):
        jogo.descanso_curto(estado, calculo, [(6, 1), (6, 1)])


def test_hit_dice_spent_before_multiclass_belong_to_the_first_class():
    ajustado = jogo.ajustar(Estado(dados_vida_gastos={"0": 1}), com_mago(2, nivel=3))
    assert ajustado.dados_vida_gastos == {"12": 1}


def test_multiclass_requires_thirteen_in_both_primaries():
    # O Bárbaro e o Mago fictícios usam Força.
    assert not [p for p in com_mago(2).pendencias if "Multiclasse" in p.texto]
    fraco = com_mago(2, atributos=PADRAO | {"Força": 10, "Inteligência": 15})
    textos = [p.texto for p in fraco.pendencias if "Multiclasse" in p.texto]
    assert any("Força 13 (você tem Força 12)" in texto for texto in textos)
    # A opção para o próximo nível traz o mesmo motivo.
    nova = next(i for i in fraco.novas_classes if i.nome == "Monge")
    assert "Força 12" in nova.motivo
    assert [i.motivo for i in calc().novas_classes] == [None, None]


def test_multiclass_gives_only_part_of_the_proficiencies():
    calculo = com_mago(2)
    assert atributo(calculo, "Força").proficiente
    assert not atributo(calculo, "Inteligência").proficiente
    inverso = calc(
        classe="phb:classe:mago", nivel=2,
        outras_classes=[OutraClasse("phb:classe:barbaro", None, [2])],
    )  # fmt: skip
    assert {"Armas Simples", "Armas Marciais"} == {item.nome for item in inverso.armas}
    assert [item.nome for item in inverso.armaduras] == ["Escudo"]
    assert "barbaro/classe.pericias" not in {item.id for item in inverso.escolhas}


def test_multiclass_choices_have_their_own_slots():
    calculo = com_mago(2, escolhas={"mago/magias.truques": ["phb:magia:faisca"]})
    assert escolha(calculo, "mago/magias.truques").selecionadas == ["phb:magia:faisca"]
    assert escolha(calculo, "mago/magias.preparadas").titulo == "Magias preparadas (Mago)"
    truque = next(item for item in calculo.magias if item.nome == "Faisca")
    assert (truque.origem, truque.classe) == ("Mago", "Mago")


def test_talent_uses_character_level_and_class_table():
    # O nível 4 de Mago é o 5 do personagem, e o talento Vigoroso conta o nível total.
    calculo = com_mago(2, 3, 4, 5)
    assert "mago/nivel.4.talento" in {item.id for item in calculo.escolhas}
    assert "nivel.4.talento" not in {item.id for item in calculo.escolhas}
    vigoroso = next(p for p in calculo.pontos_vida.parcelas if p.nome == "Vigoroso")
    assert vigoroso.valor == 10


def test_unarmored_formulas_do_not_add_up():
    monge = OutraClasse("phb:classe:monge", None, [2])
    calculo = calc(nivel=2, outras_classes=[monge], atributos=PADRAO | {"Sabedoria": 18})
    assert calculo.classe_armadura.valor == 10 + 2 + 4
    assert ataque(calculo, "desarmado").dano == "1d6"


def test_repeated_class_and_levels_above_the_sheet_are_ignored():
    repetida = OutraClasse("phb:classe:barbaro", None, [2])
    assert len(calc(nivel=2, outras_classes=[repetida]).classes) == 1
    assert len(com_mago(4, nivel=3).classes) == 1

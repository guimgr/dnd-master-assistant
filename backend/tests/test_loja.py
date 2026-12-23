"""Preços, compra e itens mágicos. Livro do Jogador, p. 213-233; Livro do Mestre, p. 216-217."""

import pytest

from app.rules_engine import dinheiro, loja
from app.rules_engine.tipos import Item
from tests.regras_ficticias import montar_catalogo
from tests.test_motor import PADRAO, ataque, atributo, calc
from tests.test_personagens import URL, api, editar, pessoa  # noqa: F401

CATALOGO = montar_catalogo()
VAZIO = {"pc": 0, "pp": 0, "pe": 0, "po": 0, "pl": 0}
ARMA = "dmg:item_magico:arma-1-2-ou-3"
COLHER = "dmg:item_magico:colher-solar"
ANEL = "dmg:item_magico:anel-de-protecao"
PERGAMINHO = "dmg:item_magico:pergaminho-de-magia"
PORRETE = "phb:equipamento:porrete"


def oferta(chave):
    return loja.abrir_oferta(chave, CATALOGO)


def precos(chave):
    return {item.nome: item.preco_pc for item in oferta(chave).variantes}


# Moedas: p. 213


@pytest.mark.parametrize(
    ("moedas", "preco", "depois"),
    [
        ({"po": 10}, 300, {"po": 7}),
        ({"po": 1}, 25, {"pp": 7, "pc": 5}),
        ({"pl": 2}, 150, {"pl": 1, "po": 8, "pp": 5}),
        # Gasta o ouro antes da platina e usa a prata que tiver.
        ({"po": 5, "pl": 3, "pp": 4}, 1520, {"pl": 2, "pp": 2}),
        ({"pe": 1, "pc": 10}, 60, {}),
        ({"pc": 5}, 0, {"pc": 5}),
    ],
)
def test_payment_and_change(moedas, preco, depois):
    pago = dinheiro.pagar(VAZIO | moedas, preco)
    assert pago == VAZIO | depois
    assert dinheiro.total(pago) == dinheiro.total(VAZIO | moedas) - preco


def test_payment_needs_enough_money():
    with pytest.raises(dinheiro.DinheiroInsuficiente, match="Custa 1.500 PO.* tem 2 PO e 3 PP"):
        dinheiro.pagar(VAZIO | {"po": 2, "pp": 3}, 150_000)


def test_money_never_appears_or_vanishes():
    for preco in range(0, 2300, 7):
        for moedas in ({"pl": 1, "pe": 3, "pc": 4, "po": 12}, {"pp": 7, "pl": 3}):
            pago = dinheiro.pagar(VAZIO | moedas, preco)
            assert min(pago.values()) >= 0
            assert dinheiro.total(pago) == dinheiro.total(VAZIO | moedas) - preco


# Preços


def test_magic_item_price_follows_rarity_and_adds_the_base_item():
    arma = oferta(ARMA)
    assert precos(ARMA) == {"+1": 400_00, "+2": 4_000_00, "+3": 40_000_00}
    base = loja.achar_base(arma, arma.variantes[0], PORRETE, CATALOGO)
    assert loja.preco_do_lote(arma.variantes[0], base) == 401_00
    assert loja.nome_completo(arma, arma.variantes[0], base) == "Porrete +1"
    with pytest.raises(loja.OfertaInvalida):
        loja.achar_base(arma, arma.variantes[0], "phb:equipamento:peitoral", CATALOGO)


def test_consumables_cost_half_and_artifacts_have_no_price():
    assert precos("dmg:item_magico:cha") == {"": 50_00}
    assert precos("dmg:item_magico:reliquia") == {"": None}


def test_spell_scroll_costs_twice_the_writing():
    assert precos(PERGAMINHO) == {"Truque": 30_00, "1º círculo": 50_00, "2º círculo": 200_00}
    pergaminho = oferta(PERGAMINHO)
    primeiro = pergaminho.variantes[1]
    base = loja.achar_base(pergaminho, primeiro, "phb:magia:bolha", CATALOGO)
    assert loja.nome_completo(pergaminho, primeiro, base) == "Pergaminho de Magia (Bolha)"
    with pytest.raises(loja.OfertaInvalida):
        loja.achar_base(pergaminho, primeiro, "phb:magia:ponte-de-mel", CATALOGO)


def test_versions_come_from_the_book_text():
    assert precos("dmg:item_magico:estatueta") == {"Gato": 4_000_00, "Rato": 400_00}
    assert precos("phb:equipamento:apito") == {"Apito": 20, "Sino": 1_200_00}
    assert oferta("phb:equipamento:grupo") is None
    assert oferta("phb:equipamento:bolinhas").lote == 20


def test_every_offer_has_a_known_department():
    ofertas = loja.listar_ofertas(CATALOGO)
    assert {item.departamento for item in ofertas} <= set(loja.DEPARTAMENTOS)


# Itens mágicos na ficha


def test_magic_weapon_adds_to_attack_and_damage():
    comum = ataque(calc(inventario=[Item("a", "Porrete", PORRETE)]), PORRETE)
    calculo = calc(inventario=[Item("b", "Porrete +2", ARMA, base=PORRETE, variante="+2")])
    magica = ataque(calculo, "b")
    assert magica.nome == "Porrete +2"
    assert magica.bonus.valor == comum.bonus.valor + 2
    assert magica.bonus_dano.valor == comum.bonus_dano.valor + 2


def test_item_without_attunement_works_as_a_common_one():
    solta = Item("c", "Colher Solar", COLHER, base=PORRETE)
    comum = ataque(calc(inventario=[Item("a", "Porrete", PORRETE)]), PORRETE).bonus.valor
    sem = ataque(calc(inventario=[solta]), "c")
    assert sem.bonus.valor == comum
    assert "Sem sintonização" in " ".join(sem.notas)
    com = Item("c", "Colher Solar", COLHER, base=PORRETE, sintonizado=True)
    assert ataque(calc(inventario=[com]), "c").bonus.valor == comum + 2


def test_magic_armor_and_ring():
    avental = Item(
        "d", "Avental", "dmg:item_magico:avental", equipado=True, base="phb:equipamento:peitoral"
    )
    calculo = calc(inventario=[avental])
    assert calculo.classe_armadura.valor == 14 + 2 + 1
    anel = Item("e", "Anel", ANEL, equipado=True, sintonizado=True)
    com_anel = calc(inventario=[avental, anel])
    assert com_anel.classe_armadura.valor == 14 + 2 + 1 + 1
    antes, depois = atributo(calculo, "Carisma"), atributo(com_anel, "Carisma")
    assert depois.salvaguarda.valor == antes.salvaguarda.valor + 1
    guardado = Item("e", "Anel", ANEL, sintonizado=True)
    assert calc(inventario=[guardado]).classe_armadura.valor == calc().classe_armadura.valor


def test_item_that_sets_an_attribute_never_lowers_it():
    manoplas = Item("f", "Manoplas", "dmg:item_magico:manoplas-do-poder-de-ogro", equipado=True)
    assert atributo(calc(inventario=[manoplas]), "Força").valor.valor == 19
    forte = calc(inventario=[manoplas], atributos=PADRAO | {"Força": 20})
    assert atributo(forte, "Força").valor.valor >= 20


def test_attunement_limit():
    itens = [Item(str(i), "Coisa", f"dmg:item_magico:x{i}", sintonizado=True) for i in range(4)]
    assert any("limite é 3" in texto for texto in calc(inventario=itens).alertas)
    assert not any("limite" in texto for texto in calc(inventario=itens[:3]).alertas)
    dois = [Item("a", "Anel", ANEL, sintonizado=True), Item("b", "Anel", ANEL, sintonizado=True)]
    assert any("um exemplar" in texto for texto in calc(inventario=dois).alertas)


def test_weight_of_variants_and_magic_items():
    itens = [
        Item("a", "Sino", "phb:equipamento:apito", variante="Sino"),
        Item("b", "Porrete +1", ARMA, base=PORRETE, variante="+1"),
        Item("c", "Anel", ANEL),
    ]
    assert calc(inventario=itens).peso == 3 + 2


# Compra e venda


def comprar(api, pessoa, situacao=200, **dados):  # noqa: F811
    resposta = api.post(f"{URL}/{pessoa['id']}/compra", json=dados)
    assert resposta.status_code == situacao, resposta.text
    return resposta.json()


def test_buy_and_sell(api, pessoa):  # noqa: F811
    editar(api, pessoa["id"], ficha={"moedas": {"po": 10}})
    ficha = comprar(api, pessoa, chave=PORRETE, lotes=3)["ficha"]
    (item,) = ficha["inventario"]
    assert (item["nome"], item["quantidade"], ficha["moedas"]["po"]) == ("Porrete", 3, 7)
    ficha = comprar(api, pessoa, chave=PORRETE)["ficha"]
    (item,) = ficha["inventario"]
    assert item["quantidade"] == 4
    venda = {"item_id": item["id"], "quantidade": 3}
    ficha = api.post(f"{URL}/{pessoa['id']}/venda", json=venda).json()["ficha"]
    assert ficha["inventario"][0]["quantidade"] == 1
    # Três vezes metade de 1 PO.
    assert (ficha["moedas"]["po"], ficha["moedas"]["pp"]) == (7, 5)
    demais = api.post(f"{URL}/{pessoa['id']}/venda", json=venda)
    assert demais.status_code == 409
    ultima = {"item_id": item["id"], "valor_pc": 1000}
    ficha = api.post(f"{URL}/{pessoa['id']}/venda", json=ultima).json()["ficha"]
    assert (ficha["inventario"], ficha["moedas"]["po"]) == ([], 17)


def test_free_items_and_agreed_prices(api, pessoa):  # noqa: F811
    ficha = comprar(api, pessoa, chave=ARMA, variante="+3", base=PORRETE, preco_pc=0)["ficha"]
    assert ficha["inventario"][0]["nome"] == "Porrete +3"
    assert ficha["moedas"]["po"] == 0
    comprar(api, pessoa, 409, chave=PORRETE)
    comprar(api, pessoa, 409, chave="dmg:item_magico:reliquia")
    editar(api, pessoa["id"], ficha={"moedas": {"po": 2}})
    pago = comprar(api, pessoa, chave="dmg:item_magico:reliquia", preco_pc=200)["ficha"]
    assert pago["moedas"]["po"] == 0


def test_ammunition_comes_in_sets(api, pessoa):  # noqa: F811
    editar(api, pessoa["id"], ficha={"moedas": {"po": 2}})
    ficha = comprar(api, pessoa, chave="phb:equipamento:bolinhas", lotes=2)["ficha"]
    assert (ficha["inventario"][0]["quantidade"], ficha["moedas"]["po"]) == (40, 0)
    venda = {"item_id": ficha["inventario"][0]["id"], "quantidade": 20}
    ficha = api.post(f"{URL}/{pessoa['id']}/venda", json=venda).json()["ficha"]
    assert ficha["moedas"]["pp"] == 5


def test_item_in_use_is_not_merged(api, pessoa):  # noqa: F811
    comprado = comprar(api, pessoa, chave=PORRETE, preco_pc=0)["ficha"]["inventario"]
    editar(api, pessoa["id"], ficha={"inventario": [comprado[0] | {"equipado": True}]})
    ficha = comprar(api, pessoa, chave=PORRETE, preco_pc=0)["ficha"]
    assert [item["quantidade"] for item in ficha["inventario"]] == [1, 1]


def test_shop_refuses_what_it_does_not_sell(api, pessoa):  # noqa: F811
    comprar(api, pessoa, 404, chave="phb:equipamento:nada")
    comprar(api, pessoa, 409, chave=ARMA, variante="+9", base=PORRETE)
    comprar(api, pessoa, 409, chave=ARMA, variante="+1")
    livre = {"id": "x", "nome": "Pedra bonita"}
    editar(api, pessoa["id"], ficha={"inventario": [livre]})
    sem_preco = api.post(f"{URL}/{pessoa['id']}/venda", json={"item_id": "x"})
    assert sem_preco.status_code == 409


def test_shop_list(api):  # noqa: F811
    lista = api.get("/api/biblioteca/loja").json()
    assert lista["departamentos"][0] == "Armas"
    porrete = next(item for item in lista["ofertas"] if item["chave"] == PORRETE)
    assert porrete["variantes"][0]["preco_pc"] == 100

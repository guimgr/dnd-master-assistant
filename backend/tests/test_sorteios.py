from itertools import cycle

import pytest

from app.core.errors import InvalidDataError
from app.models import Personagem
from app.rules_engine import lealdade, tesouro
from app.rules_engine.catalogo import Catalogo
from app.rules_engine.sorteio import jogar, montar
from app.schemas.sorteio import Gerar, GerarPnj, GerarTesouro, Sortear, TabelaResumo
from app.services.geradores import GeradorService
from app.services.sorteios import SorteioService


def dados(*valores):
    """Devolve estes resultados, em ordem."""
    fila = cycle(valores)
    return lambda lados: next(fila)


# Jogadas


@pytest.mark.parametrize(
    ("expressao", "valores", "total"),
    [
        ("3d6", (1, 2, 3), 6),
        ("2d8 × 10", (3, 4), 70),
        ("6d10 × 10.000", (1,), 60_000),
        ("1d4 − 1", (1,), 0),
        ("1d4 − 1", (4,), 3),
        ("1d6 + 6", (2,), 8),
        ("d20", (7,), 7),
    ],
)
def test_roll_as_the_book_writes(expressao, valores, total):
    assert jogar(expressao, dados(*valores)).total == total


def test_unknown_expression_is_refused():
    with pytest.raises(ValueError):
        jogar("dois dados", dados(1))


# Leitura de tabelas


def test_ranges_and_double_zero():
    (tabela,) = montar(["1d100", "Pato"], [["01-54", "A"], ["55-99", "B"], ["00", "C"]])
    assert [tabela.achar(valor).celulas[0] for valor in (1, 54, 55, 99, 100)] == list("AABBC")


def test_open_ends_accept_modifiers():
    linhas = [["4 ou menos", "A"], ["5-8", "B"], ["9 ou mais", "C"]]
    (tabela,) = montar(["1d12*", "Humor"], linhas)
    assert [tabela.achar(valor).celulas[0] for valor in (-3, 4, 5, 9, 18)] == list("AABCC")


def test_modifier_stops_at_the_last_entry():
    (tabela,) = montar(["1d4", "X"], [["1-2", "A"], ["3-4", "B"]])
    assert (tabela.achar(0).celulas, tabela.achar(9).celulas) == (["A"], ["B"])


def test_side_by_side_halves_become_one_table():
    colunas = ["1d6", "Item", "1d6", "Item"]
    (tabela,) = montar(colunas, [["1", "A", "4", "D"], ["2", "B", "5", "E"], ["3", "C", "6", "F"]])
    assert [tabela.achar(valor).celulas[0] for valor in range(1, 7)] == list("ABCDEF")


def test_groups_become_one_table_each():
    linhas = [["Bom", "1", "A"], ["", "2", "B"], ["Mau", "1", "C"], ["", "2", "D"]]
    bom, mau = montar(["Lado", "1d2", "Traço"], linhas)
    assert (bom.grupo, mau.grupo, mau.achar(1).celulas) == ("Bom", "Mau", ["C"])


@pytest.mark.parametrize(
    ("colunas", "linhas"),
    [
        (["1d4", "X"], [["1", "A"], ["2", "B"], ["4", "C"]]),  # falta o 3
        (["1d4", "X"], [["1-2", "A"], ["2-4", "B"]]),  # o 2 repete
        (["1d4", "X"], [["1", "A"], ["2", "B"]]),  # acaba antes
        (["1d2", "X"], [["1", "A"], ["?", "B"]]),  # não se lê
        (["1d2", "X"], [["1", "A"], ["2", ""]]),  # sem texto
        (["Nível", "X"], [["1", "A"]]),
        (["1d2", "X", "1d4", "Y"], [["1", "A", "1-4", "B"], ["2", "C", "", ""]]),
    ],
)
def test_incomplete_table_is_never_offered(colunas, linhas):
    assert montar(colunas, linhas) == []


# Tesouro


@pytest.mark.parametrize(
    ("nd", "total", "moeda"),
    [(0, 3, "PO"), (4, 3, "PO"), (5, 20, "PO"), (16, 20, "PL"), (17, 200, "PL"), (30, 200, "PL")],
)
def test_individual_treasure(nd, total, moeda):
    """Livro do Mestre, p. 120"""
    result = tesouro.dinheiro_individual(nd, 1, dados(1))
    assert (result.total, result.moeda) == (total, moeda)


def test_one_roll_is_multiplied_by_the_creatures():
    """p. 120"""
    result = tesouro.dinheiro_individual(2, 5, dados(2))
    assert (result.jogada.total, result.total) == (6, 30)
    assert tesouro.dinheiro_individual(2, 5, dados(2), media=True).total == 50


@pytest.mark.parametrize(("nd", "total"), [(4, 200), (5, 800), (11, 8_000), (20, 60_000)])
def test_hoard_money(nd, total):
    """p. 120"""
    assert tesouro.dinheiro_de_covil(nd, dados(1)).total == total


@pytest.mark.parametrize(
    ("nivel", "valor", "raridade"),
    [
        (1, 54, "Comum"), (4, 55, "Incomum"), (4, 100, "Raro"), (5, 98, "Raro"),
        (10, 99, "Muito raro"), (11, 94, "Lendário"), (16, 11, "Comum"),
        (17, 1, "Raro"), (20, 21, "Muito raro"), (20, 100, "Lendário"),
    ],
)  # fmt: skip
def test_rarity_by_level(nivel, valor, raridade):
    """p. 218"""
    assert tesouro.raridade(nivel, valor) == raridade


# Lealdade


@pytest.mark.parametrize(
    ("valor", "resultado", "trecho"),
    [(-2, 0, "Não age mais"), (1, 1, "Tenuemente"), (9, 9, "Tenuemente"), (10, 10, "Arrisca"),
     (30, 17, "Arrisca")],
)  # fmt: skip
def test_loyalty(valor, resultado, trecho):
    """p. 97"""
    result = lealdade.avaliar(valor, lealdade.maximo([12, 17, 8]))
    assert (result.valor, result.maximo) == (resultado, 17)
    assert trecho in result.significado


def test_initial_loyalty_is_half_of_the_maximum():
    """p. 97"""
    assert lealdade.inicial(lealdade.maximo([17])) == 8
    assert lealdade.maximo([24]) == 20


# Serviço, com tabelas inventadas


def tabela(titulo, colunas, linhas):
    (lida,) = montar(colunas, linhas)
    resumo = TabelaResumo(
        id=titulo, titulo=titulo, secao="Lagoa", dado=lida.dado, colunas=lida.colunas,
        ref={"livro": "dmg", "pagina": 1},
    )  # fmt: skip
    return titulo, (resumo, lida)


def duas(titulo, *colunas):
    return tabela(
        titulo, ["1d2", *colunas], [["1", *("a" for _ in colunas)], ["2", *"bcd"[: len(colunas)]]]
    )


TABELAS = dict(
    [
        *(duas(f"{n}: Nomes {n}", "Nome", "Sobrenome") for n in range(1, 7)),
        duas("Aparência do PNJ", "X"),
        duas("Segredos do PNJ", "X"),
        duas("Atitude Inicial", "X"),
        *(duas(f"Traços de Personalidade por Alinhamento: {p}", "X")
          for p in ("Bom", "Mau", "Neutro", "Ordeiro", "Caótico")),
        duas("Nomes de Tavernas", "Primeira", "Segunda"),
        *(duas(titulo, "X") for titulo in (
            "Situações de Aventura dos Níveis 5 a 10", "Clímax da Aventura", "Ganchos do Acaso",
            "Traços Definidores", "Reivindicações de Fama", "Calamidades Atuais",
            "Líderes Locais", "Lojas Aleatórias", "Peculiaridades da Masmorra",
            "Relações entre os Monstros", "Estados de Ruína",
        )),
        *(tabela(f"{tema} — {raridade}", ["1d100", "Item"], [["01-00", f"{tema} {raridade}"]])
          for tema in tesouro.TEMAS
          for raridade in ("Comuns", "Incomuns", "Raros", "Muito Raros", "Lendários")),
    ]
)  # fmt: skip


def servico(*valores):
    return SorteioService(TABELAS, Catalogo([]), dados(*valores))


def test_each_column_can_have_its_own_roll():
    pedido = {"tabela": "1: Nomes 1"}
    juntas = servico(1, 2).draw(Sortear(**pedido))
    assert [(r.valor, r.texto) for r in juntas.resultados] == [(1, "a"), (1, "a")]
    separadas = servico(1, 2).draw(Sortear(**pedido, por_coluna=True))
    assert [(r.valor, r.texto) for r in separadas.resultados] == [(1, "a"), (2, "c")]


def test_npc_uses_the_chosen_alignment():
    result = servico(2).npc(GerarPnj(alinhamento="Ordeiro e Mau"))
    assert not result.alinhamento_sorteado
    assert [item.campo for item in result.sugestoes] == [
        "nome", "aparencia", "personalidade", "segredo", "atitude",
    ]  # fmt: skip
    traits = result.sugestoes[2]
    assert [fonte.titulo.split(": ")[1] for fonte in traits.fontes] == ["Ordeiro", "Mau"]
    assert traits.texto == "b, b"


def test_npc_can_redo_one_field():
    result = servico(1).npc(GerarPnj(campos=["segredo"]))
    assert result.alinhamento_sorteado
    assert [item.campo for item in result.sugestoes] == ["segredo"]


def test_neutral_alignment_has_one_trait():
    result = servico(1).npc(GerarPnj(alinhamento="Neutro", campos=["personalidade"]))
    assert result.sugestoes[0].texto == "a"


def test_hoard_items_follow_rarity_and_theme():
    # 2d4 (1, 1), itens 1d4 − 1 (3 → 2); por item: raridade, tema e item.
    result = servico(1, 1, 3, 60, 2, 50, 10, 4, 99).treasure(GerarTesouro(tipo="covil", nd=3))
    assert (result.dinheiro.total, result.quantos_itens.total) == (200, 2)
    assert [(i.raridade, i.tema, i.texto, i.valor_po) for i in result.itens] == [
        ("Incomum", "Bélicos", "Bélicos Incomuns", 400),
        ("Comum", "Religiosos", "Religiosos Comuns", 100),
    ]


def test_chosen_theme_needs_no_roll():
    result = servico(1, 1, 2, 60, 50).treasure(GerarTesouro(tipo="covil", nd=3, tema="Arcanos"))
    assert [(i.tema, i.tema_d4, i.item_d100) for i in result.itens] == [("Arcanos", None, 50)]



# Geradores


def gerar(*valores, **pedido):
    return GeradorService(servico(*valores)).generate(Gerar(**pedido)).sugestoes


def test_adventure_uses_the_table_of_the_level():
    # O segundo dado escolhe o tipo de gancho.
    situacao, gancho, climax = gerar(2, 3, 1, 2, tipo="aventura", nivel=7)
    assert (situacao.rotulo, situacao.texto) == ("Situação, níveis 5 a 10", "b")
    assert (gancho.rotulo, gancho.texto, climax.texto) == ("Gancho do Acaso", "a", "b")


def test_settlement_size_says_when_no_table_was_used():
    (escolhido,) = gerar(1, tipo="assentamento", tamanho="Cidade", campos=["tamanho"])
    assert "200.000 PO" in escolhido.texto and not escolhido.nota
    (sorteado,) = gerar(2, tipo="assentamento", campos=["tamanho"])
    assert sorteado.texto.startswith("Vila") and "sem tabela" in sorteado.nota
    campos = [s.campo for s in gerar(1, tipo="assentamento", quantos=2)]
    assert campos == [
        "tamanho", "traco", "fama", "calamidade", "lider", "taverna", "loja-1", "loja-2",
    ]  # fmt: skip


def test_tavern_name_rolls_each_part():
    nome, dono, *_ = gerar(1, 2, tipo="taverna", campos=["taverna", "aparencia"])
    assert (nome.texto, dono.rotulo) == ("a c", "Aparência")
    assert len(gerar(1, tipo="taverna")) == 5


def test_dungeon_areas():
    area = gerar(5, 2, tipo="masmorra", quantos=3, campos=["area-3"])[0]
    assert (area.rotulo, area.texto) == ("Área 3: Cripta", "b")
    assert "sem tabela" in area.nota
    with pytest.raises(InvalidDataError):
        gerar(1, tipo="masmorra", quantos=3, campos=["area-4"])


# API


def test_api_without_books(client):
    assert client.get("/api/sorteios/tabelas").json() == []
    assert client.post("/api/sorteios", json={"tabela": "nada"}).status_code == 404
    response = client.post("/api/sorteios/pnj", json={})
    assert response.status_code == 409
    assert "Importe" in response.json()["detail"] or "importadas" in response.json()["detail"]
    individual = client.post("/api/sorteios/tesouro", json={"tipo": "individual", "nd": 1})
    assert 3 <= individual.json()["dinheiro"]["total"] <= 18
    quick = client.get("/api/sorteios/improviso").json()
    assert (len(quick["cds"]), quick["dano"][0]["mortal"]) == (6, "2d10")


def test_loyalty_follows_the_party(client):
    campanha = client.post("/api/campanhas", json={"nome": "Lagoa"}).json()["id"]
    nova = {"campanha_id": campanha, "tipo": "pnj", "nome": "Mira"}
    url = f"/api/entidades/{client.post('/api/entidades', json=nova).json()['id']}"

    def mudar(espera=200, **dados):
        response = client.post(f"{url}/lealdade", json=dados)
        assert response.status_code == espera, response.text
        return response.json().get("lealdade")

    mudar(422, acao="comecar")
    mudar(409, acao="mudar", valor=1)
    session = next(client.app.state.database.session())
    for nome, carisma in (("Broa", 16), ("Milho", 9)):
        ficha = {"atributos": {"Carisma": carisma}}
        session.add(Personagem(nome=nome, campanha_id=campanha, ficha=ficha, estado={}))
    session.commit()
    assert mudar(acao="comecar")["valor"] == 8
    assert mudar(acao="mudar", valor=20)["valor"] == 16
    assert mudar(acao="mudar", valor=-20)["valor"] == 0
    assert client.get(url).json()["lealdade"]["maximo"] == 16
    assert mudar(acao="parar") is None

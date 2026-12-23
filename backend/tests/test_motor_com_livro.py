"""Confere o motor com o Livro do Jogador importado. Sem o livro, estes testes são pulados."""

import random
import re
from dataclasses import replace

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import ROOT
from app.core.knowledge import KnowledgeDatabase
from app.models import Base
from app.models.conhecimento import Registro as Linha
from app.models.conhecimento import Secao
from app.rules_engine import (
    armadilha,
    bastiao,
    batalha,
    dinheiro,
    encontro,
    eventos_bastiao,
    improviso,
    itens_magicos,
    loja,
    lugares,
    ordens,
    perseguicao,
    tatica,
    tesouro,
    viagem,
)
from app.rules_engine.base import (
    ATRIBUTOS,
    CONJUNTO_POR_CLASSE,
    CUSTO_PONTOS,
    ESPACOS_MULTICLASSE,
    GANHOS_MULTICLASSE,
    IDIOMAS_COMUNS,
    IDIOMAS_RAROS,
    PERICIAS,
    XP_POR_NIVEL,
    bonus_proficiencia,
    normalizar,
)
from app.rules_engine.efeitos import EFEITOS
from app.rules_engine.equipamento import ler_pacote, separar_pacotes
from app.rules_engine.ficha import calcular
from app.rules_engine.montagem import Montagem
from app.rules_engine.tipos import Ficha, OutraClasse
from app.schemas.sorteio import Gerar, GerarPnj, GerarTesouro
from app.services.catalogo import CatalogoLoader
from app.services.criaturas import CriaturaService
from app.services.geradores import GeradorService
from app.services.sorteios import SorteioService, TabelaLoader

BOOKS = KnowledgeDatabase(ROOT / "data/database/conhecimento.db")
# Nomes que o livro escreve de um jeito no texto e de outro na lista.
MAGIAS_SEM_REGISTRO = {"Mãos Ardentes"}


@pytest.fixture(scope="module")
def catalogo():
    if not BOOKS.available:
        pytest.skip("Os livros não foram importados")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        catalogo = CatalogoLoader(BOOKS).load(session)
    if not catalogo.listar("classe"):
        pytest.skip("O Livro do Jogador não foi importado")
    return catalogo


@pytest.fixture(scope="module")
def tabelas(catalogo):
    with BOOKS.session() as books:
        blocos = books.scalars(select(Secao.blocos).where(Secao.livro_codigo == "phb"))
        return {
            b["titulo"]: b["linhas"] for lista in blocos for b in lista if b["tipo"] == "tabela"
        }


def numero(texto):
    return int(re.sub(r"\D", "", texto))


def test_tables_copied_into_the_engine(tabelas):
    evolucao = tabelas["Evolução do Personagem"]
    assert [numero(linha[1]) for linha in evolucao] == list(XP_POR_NIVEL)
    assert [numero(linha[2]) for linha in evolucao] == [bonus_proficiencia(n) for n in range(1, 21)]
    multiclasse = tabelas["Conjurador Multiclasse: Espaços de Magia por Círculo de Magia"]
    espacos = [tuple(int(i) for i in linha[1:] if i.isdigit()) for linha in multiclasse]
    assert espacos == list(ESPACOS_MULTICLASSE)


def test_every_effect_points_to_a_real_feature(catalogo):
    reais = set()
    for categoria, campo in (("classe", "caracteristicas"), ("subclasse", "caracteristicas"),
                             ("especie", "tracos")):  # fmt: skip
        for registro in catalogo.listar(categoria):
            reais |= {(registro.chave, item["nome"]) for item in registro.dados[campo]}
    reais |= {(registro.chave, "") for registro in catalogo.listar("talento")}
    assert set(EFEITOS) <= reais


def test_every_starting_package_is_understood(catalogo):
    sem_registro = set()
    for origem in catalogo.listar("classe") + catalogo.listar("antecedente"):
        texto = origem.dados.get("equipamento_inicial") or origem.dados["equipamento"]
        for pacote in separar_pacotes(texto).values():
            lido = ler_pacote(pacote, catalogo, "Kit de Disfarce")
            assert lido.moedas_po
            sem_registro |= {item.nome for item in lido.itens if item.chave is None}
    assert sem_registro == {"Kit de Explorador", "Livro de Magias"}


def completar(ficha, catalogo, sorteio):
    """Escolhe ao acaso, entre o que está disponível, até não faltar nada."""
    for _ in range(150):
        calculo = calcular(ficha, catalogo)
        faltando = next(
            (
                slot
                for slot in calculo.escolhas
                if not slot.opcional and len(slot.selecionadas) < slot.quantidade
            ),
            None,
        )
        if faltando is None:
            return ficha, calculo
        atuais = list(faltando.selecionadas)
        if faltando.magias:
            filtro = Montagem(ficha, catalogo)
            candidatos = [
                magia.chave
                for magia in catalogo.listar("magia")
                if magia.chave not in atuais
                and not filtro.recusa_magia(magia.chave, faltando.magias)
            ]
        else:
            candidatos = [
                opcao.valor
                for opcao in faltando.opcoes
                if opcao.disponivel and (opcao.repetivel or opcao.valor not in atuais)
            ]
        assert candidatos, (faltando.id, atuais)
        atuais.append(sorteio.choice(candidatos))
        ficha = replace(ficha, escolhas=ficha.escolhas | {faltando.id: atuais})
    raise AssertionError("A ficha não terminou")


def test_every_subclass_reaches_level_twenty(catalogo):
    sorteio = random.Random(55)
    especies, antecedentes = catalogo.listar("especie"), catalogo.listar("antecedente")
    classes = {item.nome: item for item in catalogo.listar("classe")}
    soltas = set()
    for posicao, subclasse in enumerate(catalogo.listar("subclasse")):
        classe = classes[subclasse.dados["classe"]]
        inicial = Ficha(
            nivel=20,
            classe=classe.chave,
            subclasse=subclasse.chave,
            especie=especies[posicao % len(especies)].chave,
            antecedente=antecedentes[posicao % len(antecedentes)].chave,
            atributos=dict(zip(ATRIBUTOS, CONJUNTO_POR_CLASSE[classe.nome], strict=True)),
            equipamento_recebido=True,
        )
        ficha, calculo = completar(inicial, catalogo, sorteio)
        assert calculo.pendencias == [], subclasse.nome
        assert calculo.bonus_proficiencia.valor == 6
        soltas |= {magia.nome for magia in calculo.magias if magia.chave is None}
        nivel_1 = calcular(replace(ficha, nivel=1, subclasse=None), catalogo)
        assert nivel_1.pontos_vida.valor < calculo.pontos_vida.valor
    assert soltas <= MAGIAS_SEM_REGISTRO


def test_names_copied_into_the_engine(catalogo):
    with BOOKS.session() as books:
        paginas = books.execute(
            select(Secao.pagina_impressa, Secao.blocos).where(
                Secao.livro_codigo == "phb", Secao.pagina_impressa.in_((13, 37, 38))
            )
        ).all()
    texto = {p: "" for p in (13, 37, 38)}
    for pagina, blocos in paginas:
        texto[pagina] += normalizar(str(blocos))
    for nome, atributo in PERICIAS.items():
        assert normalizar(nome) in texto[13], nome
        assert atributo in ATRIBUTOS
    for nome in (*IDIOMAS_COMUNS, *IDIOMAS_RAROS):
        assert normalizar(nome) in texto[37], nome
    for classe, valores in CONJUNTO_POR_CLASSE.items():
        linha = str([classe, *map(str, valores)]).strip("[]")
        assert normalizar(linha) in texto[38], classe
    for valor, custo in CUSTO_PONTOS.items():
        assert f"'{valor}', '{custo}'" in texto[38], valor


def test_multiclass_proficiencies_match_the_book(catalogo):
    with BOOKS.session() as books:
        secoes = dict(
            books.execute(
                select(Secao.pagina_impressa, Secao.blocos).where(
                    Secao.livro_codigo == "phb",
                    Secao.titulo == "Como um Personagem Multiclasse",
                )
            ).all()
        )
    assert set(secoes) == {ganhos.pagina for ganhos in GANHOS_MULTICLASSE.values()}
    for classe, ganhos in GANHOS_MULTICLASSE.items():
        texto = secoes[ganhos.pagina][0]["texto"]
        assert f"Traços Básicos de {classe}" in texto
        assert ("armas Marciais" in texto) == bool(ganhos.armas), classe
        for treino in ("Leve", "Média", "Pesada", "Escudo"):
            assert (treino in texto) == (treino in ganhos.armaduras), (classe, treino)
        assert ("em uma perícia" in texto) == bool(ganhos.pericias), classe
        assert ("Instrumento Musical" in texto) == bool(ganhos.instrumentos), classe
        assert ("Ferramentas de Ladrão" in texto) == bool(ganhos.ferramentas), classe


def misturar(catalogo, *classes, **mudancas):
    """Níveis em sequência: ("guardiao", 4), ("feiticeiro", 3) é Guardião 4 / Feiticeiro 3."""
    (inicial, total), *resto = classes
    outras = []
    for sufixo, quantidade in resto:
        niveis = list(range(total + 1, total + quantidade + 1))
        outras.append(OutraClasse(f"phb:classe:{sufixo}", mudancas.pop(sufixo, None), niveis))
        total += quantidade
    ficha = Ficha(
        nivel=total, classe=f"phb:classe:{inicial}", outras_classes=outras,
        atributos=dict.fromkeys(ATRIBUTOS, 14), metodo_atributos="manual", **mudancas,
    )  # fmt: skip
    return calcular(ficha, catalogo)


def test_multiclass_spell_slots_from_the_book_example(catalogo):
    # p. 45: Guardião 4 / Feiticeiro 3 tem os espaços de um conjurador de nível 5.
    calculo = misturar(catalogo, ("guardiao", 4), ("feiticeiro", 3))
    assert [i.total for i in calculo.espacos] == [4, 3, 2]
    vagas = {i.id: i for i in calculo.escolhas}
    guardiao, feiticeiro = vagas["magias.preparadas"], vagas["feiticeiro/magias.preparadas"]
    assert (guardiao.quantidade, guardiao.magias.circulo_maximo) == (5, 1)
    assert (feiticeiro.quantidade, feiticeiro.magias.circulo_maximo) == (6, 2)
    assert vagas["feiticeiro/magias.truques"].quantidade == 4


def test_multiclass_slots_for_other_mixes(catalogo):
    # Só uma classe conjura: vale a tabela dela.
    so_uma = misturar(catalogo, ("guerreiro", 2), ("paladino", 5))
    assert [i.total for i in so_uma.espacos] == [4, 2]
    # O pacto fica separado.
    pacto = misturar(catalogo, ("bruxo", 3), ("mago", 1))
    assert ([i.total for i in pacto.espacos], pacto.pacto.circulo) == ([2], 2)
    # Um terço dos níveis de Cavaleiro Místico, arredondado para baixo.
    mistico = misturar(
        catalogo, ("guerreiro", 7), ("mago", 1), subclasse="phb:subclasse:cavaleiro-mistico"
    )
    assert [i.total for i in mistico.espacos] == [4, 2]


def test_multiclass_same_feature_in_two_classes(catalogo):
    calculo = misturar(catalogo, ("clerigo", 3), ("paladino", 5))
    recursos = {i.nome: i.maximo for i in calculo.recursos}
    assert recursos["Canalizar Divindade"] == 2
    assert recursos["Canalizar Divindade (Paladino)"] == 2
    assert calculo.ataques_por_acao == 2
    dois = misturar(catalogo, ("guerreiro", 5), ("paladino", 5))
    assert dois.ataques_por_acao == 2
    assert [(i.lados, i.total) for i in dois.dados_vida] == [(10, 10)]


def test_warlock_invocations_use_the_warlock_level(catalogo):
    calculo = misturar(catalogo, ("guerreiro", 5), ("bruxo", 2))
    vaga = next(i for i in calculo.escolhas if i.id == "bruxo/classe.invocacoes")
    motivos = {i.nome: i.motivo for i in vaga.opcoes}
    assert "nível 5 (você está no 2)" in motivos["Passo Ascendente"]


def test_every_pair_of_classes_can_be_finished(catalogo):
    sorteio = random.Random(7)
    subclasses = catalogo.listar("subclasse")
    classes = catalogo.listar("classe")
    for posicao, inicial in enumerate(classes):
        for outra in classes[posicao + 1 :]:
            sub = [
                sorteio.choice([i.chave for i in subclasses if i.dados["classe"] == c.nome])
                for c in (inicial, outra)
            ]
            troca = sorted(sorteio.sample(range(2, 11), 5))
            ficha = Ficha(
                nivel=10, classe=inicial.chave, subclasse=sub[0],
                outras_classes=[OutraClasse(outra.chave, sub[1], troca)],
                especie="phb:especie:humano", antecedente="phb:antecedente:soldado",
                atributos=dict.fromkeys(ATRIBUTOS, 14), metodo_atributos="manual",
                equipamento_recebido=True,
            )  # fmt: skip
            _, calculo = completar(ficha, catalogo, sorteio)
            assert calculo.pendencias == [], (inicial.nome, outra.nome)
            assert [i.nivel for i in calculo.classes] == [5, 5]


def test_shop_prices_match_the_books(catalogo):
    with BOOKS.session() as books:
        linhas = books.execute(
            select(Secao.livro_codigo, Secao.titulo, Secao.blocos).where(
                Secao.titulo.in_(("Valor de Itens Mágicos por Raridade", "Truques", "Moedas"))
            )
        ).all()
    tabelas = {
        bloco["titulo"]: bloco["linhas"]
        for _, _, blocos in linhas for bloco in blocos if bloco["tipo"] == "tabela"
    }  # fmt: skip
    if "Raridade e Valor de Itens Mágicos" not in tabelas:
        pytest.skip("O Livro do Mestre não foi importado")
    valores = {}
    for a, valor_a, b, valor_b in tabelas["Raridade e Valor de Itens Mágicos"]:
        valores |= {a: valor_a, b: valor_b}
    assert valores.pop("Artefato") == "Inestimável"
    assert {nome: numero(valor) for nome, valor in valores.items()} == loja.VALOR_POR_RARIDADE
    custos = [numero(linha[2]) for linha in tabelas["Custos de Pergaminho Mágico"]]
    assert custos == list(loja.CUSTO_DE_ESCREVER)
    assert len(tabelas["Valores das Moedas"]) == len(dinheiro.VALOR)


def test_every_magic_item_can_be_sold(catalogo):
    if not catalogo.listar("item_magico"):
        pytest.skip("O Livro do Mestre não foi importado")
    chaves = {item.chave for item in catalogo.listar("item_magico")}
    assert chaves >= loja.CONSUMIVEIS
    sufixos = {chave.rsplit(":", 1)[1] for chave in chaves}
    citados = {*itens_magicos.BONUS, *itens_magicos.VALOR_DE_ATRIBUTO, itens_magicos.CINTURAO}
    assert citados | {nome for nome, _ in itens_magicos.BONUS_POR_VERSAO} <= sufixos
    for registro in catalogo.listar("item_magico"):
        oferta = loja.ofertar(registro, catalogo)
        assert oferta.variantes, registro.nome
        for variante in oferta.variantes:
            assert (variante.preco_pc is None) == (variante.raridade == "Artefato"), registro.nome
        if registro.dados["subtipo"]:
            assert oferta.bases, registro.nome


def test_book_price_example(catalogo):
    # Livro do Mestre, p. 217: armadura de placas +1 vale 5.500 PO.
    oferta = loja.abrir_oferta("dmg:item_magico:armadura-1-2-ou-3", catalogo)
    if oferta is None:
        pytest.skip("O Livro do Mestre não foi importado")
    placas = next(item for item in oferta.bases if item.nome == "Placas")
    assert loja.preco_do_lote(oferta.variantes[0], placas) == 5_500_00
    # p. 296: dez munições +1 valem uma poção incomum. O Livro do Jogador vende Poção de Cura a 50.
    municao = loja.abrir_oferta("dmg:item_magico:municao-1-2-ou-3", catalogo)
    assert (municao.lote, municao.variantes[0].preco_pc) == (10, 200_00)
    pocao = loja.abrir_oferta("dmg:item_magico:pocao-de-cura", catalogo)
    comum = catalogo.abrir("phb:equipamento:pocao-de-cura", "equipamento")
    assert pocao.variantes[0].preco_pc == comum.dados["custo_pc"]


def test_magic_bonuses_read_from_the_book(catalogo):
    if not catalogo.listar("item_magico"):
        pytest.skip("O Livro do Mestre não foi importado")
    lidos = {
        item.nome: valor
        for item in catalogo.listar("item_magico")
        if (valor := loja.bonus_magico(item, ""))
    }
    esperados = {
        1: ("Adaga Peçonhenta", "Arco de Energia", "Armadura Demoníaca",
            "Corselete de Couro Deslumbrante", "Cota de Malha Élfica", "Espada da Vingança",
            "Lâmina da Sorte", "Lórica de Escamas Dracônicas", "Maça da Destruição",
            "Machado do Carrasco", "Machado-berserker", "Martelo do Trovão",
            "Matadora de Dragões", "Matadora de Gigantes"),
        2: ("Armadura de Placas do Povo Anão", "Bastão do Acrobata",
            "Cajado da Trovoada Relampejante", "Cajado das Matas", "Cajado do Poder",
            "Cajado dos Conjuradores", "Cimitarra da Velocidade", "Escudo do Cavaleiro",
            "Lâmina Solar", "Sorvedora das Nove Almas"),
        3: ("Cajado do Agravo", "Cota de Malha Ifriti", "Defensora", "Espada das Respostas",
            "Espada de Kas", "Espada Vorpal", "Machado dos Senhores Anões",
            "Martelo Arremessável dos Anões", "Onda", "Opressor", "Rasganegra",
            "Vingadora Sagrada"),
    }  # fmt: skip
    assert lidos == {nome: valor for valor, nomes in esperados.items() for nome in nomes}


def test_encounter_budget_matches_the_book():
    """Livro do Mestre, p. 115"""
    if not BOOKS.available:
        pytest.skip("Os livros não foram importados")
    with BOOKS.session() as books:
        tables = [
            block
            for blocks in books.scalars(select(Secao.blocos).where(Secao.livro_codigo == "dmg"))
            for block in blocks
            if block["tipo"] == "tabela" and "provisao de xp" in normalizar(block["titulo"] or "")
        ]
    if not tables:
        pytest.skip("Livro do Mestre não importado")
    rows = [[int(cell.replace(".", "")) for cell in row] for row in tables[0]["linhas"]]
    assert [tuple(row[1:]) for row in rows[-20:]] == list(encontro.PROVISAO)


def test_book_creatures_are_ready_for_combat(catalogo):
    prontas = {i.dados.nome: i.dados for i in CriaturaService(None, catalogo)._from_books()}
    assert len(prontas) >= 50
    esqueleto = prontas["Esqueleto"]
    assert (esqueleto.pv_maximo, esqueleto.classe_armadura, esqueleto.bonus_iniciativa) == (
        13, 14, 3,
    )  # fmt: skip
    assert esqueleto.vulnerabilidades == ["Contundente"]
    assert esqueleto.imunidades == ["Venenoso", "Envenenado", "Exaustão"]
    assert not {"Espírito Bestial", "Objetos Animados"} & prontas.keys()


def test_damage_types_and_conditions_match_the_book(catalogo):
    """p. 377 e 363-372"""
    assert batalha.INCAPACITANTES <= {item.chave for item in catalogo.listar("condicao")}
    with BOOKS.session() as books:
        blocks = books.scalars(
            select(Linha.blocos).where(Linha.chave == "phb:glossario:tipos-de-dano")
        ).one()
    table = next(block for block in blocks if block["tipo"] == "tabela")
    assert [row[0] for row in table["linhas"]] == list(batalha.TIPOS_DE_DANO)


@pytest.fixture(scope="module")
def sorteaveis(catalogo):
    found = TabelaLoader(BOOKS).load()
    if not any(summary.titulo == "Aparência do PNJ" for summary, _ in found.values()):
        pytest.skip("O Livro do Mestre não foi importado")
    return found


def _table(titulo):
    with BOOKS.session() as books:
        for blocks in books.scalars(select(Secao.blocos).where(Secao.livro_codigo == "dmg")):
            for block in blocks:
                if block["tipo"] == "tabela" and block["titulo"] == titulo:
                    return block["linhas"]
    raise AssertionError(titulo)


def test_treasure_tables_match_the_book(sorteaveis):
    """Livro do Mestre, p. 120, 217 e 218"""

    def money(text):
        rolled, average, coin = re.match(r"^(.+) \(([\d.]+)\) (P[OL])$", text).groups()
        return rolled, int(average.replace(".", "")), coin

    levels = ["0-4", "5-10", "11-16", "17+"]
    assert _table("Tesouro Individual Aleatório") == [
        [level, f"{row[1]} ({row[2]}) {row[3]}"]
        for level, row in zip(levels, tesouro.INDIVIDUAL, strict=True)
    ]
    hoard = _table("Tesouro de Covil Aleatório")
    assert [(row[0], *money(row[1]), row[2]) for row in hoard] == [
        (level, *row[1:]) for level, row in zip(levels, tesouro.COVIL, strict=True)
    ]
    rarity = _table("Raridade Aleatória de Itens Mágicos")
    assert tuple(row[0] for row in rarity) == tesouro.RARIDADES
    for column, (_, limits) in enumerate(tesouro.RARIDADE_POR_NIVEL, start=1):
        cells = [row[column] for row in rarity]
        assert tuple(0 if c == "—" else int(c[-2:]) or 100 for c in cells) == limits
    values = _table("Raridade e Valor de Itens Mágicos")
    pairs = [(row[i], row[i + 1]) for i in (0, 2) for row in values]
    assert {name: f"{value:,} PO".replace(",", ".") for name, value in tesouro.VALOR.items()} == {
        name: value for name, value in pairs if name != "Artefato"
    }


def test_quick_numbers_match_the_book(sorteaveis):
    """p. 29 e 31"""
    pairs = [(row[i], int(row[i + 1])) for i in (0, 2) for row in _table("CDs Típicas")]
    assert tuple(pairs) == improviso.CDS
    assert [[r[0], *(re.search(r"\((.+)\)", c)[1] for c in r[1:])] for r in
            _table("Nível e Gravidade do Dano")] == [
        [f"{low}-{high}", light, deadly] for low, high, light, deadly in improviso.GRAVIDADE
    ]  # fmt: skip


def test_every_treasure_item_has_its_description(sorteaveis, catalogo):
    service = SorteioService(sorteaveis, catalogo)
    themed = [table for summary, table in sorteaveis.values() if " — " in summary.titulo]
    assert len(themed) == 20
    names = {entry.celulas[0] for table in themed for entry in table.entradas}
    assert [name for name in sorted(names) if service._item_key(name) is None] == []
    fire = service._item_key("Cinturão da força de gigante do fogo")
    assert catalogo.nome(fire) == "Cinturão da Força de Gigante"
    assert catalogo.nome(service._item_key("Armadura +3")) == "Armadura +1, +2 ou +3"


def test_generators_run_with_the_real_tables(sorteaveis, catalogo):
    service = SorteioService(sorteaveis, catalogo)
    for _ in range(30):
        assert all(item.texto for item in service.npc(GerarPnj()).sugestoes)
        for level in (1, 5, 11, 17):
            service.treasure(GerarTesouro(tipo="covil", nd=level, nivel=level))


# Bastiões


def _section(titulo):
    with BOOKS.session() as books:
        query = select(Secao.blocos).where(Secao.livro_codigo == "dmg", Secao.titulo == titulo,
                                           Secao.pagina_impressa > 332)  # fmt: skip
        return books.scalars(query).one()


def _lines(titulo):
    return [b["linhas"] for b in _section(titulo) if b["tipo"] == "tabela"]


def _facilities(catalogo):
    found = {r.chave.rsplit(":", 1)[1]: r for r in catalogo.listar("instalacao_bastiao")}
    if not found:
        pytest.skip("O Livro do Mestre não foi importado")
    return found


def test_bastion_numbers_match_the_book(catalogo):
    _facilities(catalogo)
    (construir,) = _lines("Adicionando Instalações Básicas")
    assert {a: (numero(b), numero(c)) for a, b, c in construir} == bastiao.CONSTRUIR
    (ampliar,) = _lines("Ampliando Instalações Básicas")
    assert {a.split(" ")[0]: (numero(b), numero(c)) for a, b, c in ampliar} == bastiao.AMPLIAR
    (espaco,) = _lines("Espaço da Instalação")
    assert {a: numero(b) for a, b in espaco} == bastiao.AREA
    (apostas,) = _lines("Salão de Jogos")
    maximo = [numero(a.split("-")[1]) or 100 for a, _ in apostas]
    assert [*zip(maximo, (b.removesuffix(" PO") for _, b in apostas), strict=True)] == [
        *ordens.APOSTAS
    ]
    criaturas, por_nd = _lines("Zoológico")
    assert {a: (b, numero(c)) for a, b, c in criaturas} == ordens.CRIATURAS
    assert {a: numero(b) for a, b in por_nd} == ordens.CUSTO_POR_ND


def test_bastion_events_match_the_book(catalogo):
    _facilities(catalogo)
    (eventos,) = _lines("Eventos de Bastião")
    maximo = [numero(a.split("-")[1]) or 100 for a, _ in eventos]
    assert [*zip(maximo, (b for _, b in eventos), strict=True)] == [*eventos_bastiao.EVENTOS]
    (tesouros,) = _lines("Tesouro")
    for (faixa, texto), (ate, tabela) in zip(tesouros, eventos_bastiao.TESOUROS, strict=True):
        assert (numero(faixa.split("-")[1]) or 100) == ate
        # O livro escreve "Itens Mágicos Incomum" em uma das linhas.
        assert normalizar(tabela).removesuffix("ns").removesuffix("s") in normalizar(texto)


def test_every_facility_has_its_order_and_setup(catalogo):
    especiais = _facilities(catalogo)
    assert set(ordens.OPCOES) == set(especiais)
    for tipo, registro in especiais.items():
        assert {o.ordem for o in ordens.OPCOES[tipo]} - {""} == {registro.dados["ordem"]}
        texto = normalizar(str(_section(registro.nome)))
        assert (tipo in bastiao.REPETIVEIS) == ("pode ter mais de um" in texto)
        assert (tipo in bastiao.AMPLIAR_ESPECIAL) == ("voce pode ampliar" in texto)
        if tipo in bastiao.PREPARO and tipo != "sede-de-guilda":
            assert all(normalizar(o) in texto for o in bastiao.PREPARO[tipo].opcoes)
    assert set(especiais) >= set(bastiao.PREPARO) | set(bastiao.AMPLIAR_ESPECIAL)


def _answer(campo, catalogo):
    if campo.tipo == "escolha":
        return campo.opcoes[0]
    if campo.tipo == "numero":
        return str(max(campo.minimo, 0))
    return "phb:equipamento:perfume" if campo.tipo == "equipamento" else "Pato"


def test_every_order_is_given_and_finished(catalogo, sorteaveis):
    """Critério da Fase 5: um turno completo para cada tipo de ordem."""
    sorteio = SorteioService(sorteaveis, catalogo)
    feitas = set()
    for tipo, registro in _facilities(catalogo).items():
        for opcao in ordens.OPCOES[tipo]:
            guildas = bastiao.GUILDAS if tipo == "sede-de-guilda" else ("",)
            for guilda in guildas:
                item = bastiao.abrir_especial("a", registro)
                preparo = bastiao.PREPARO.get(tipo)
                item.preparo = [guilda] if guilda else list(preparo.opcoes[:1]) if preparo else []
                contexto = ordens.Contexto(
                    bastiao.Bastiao(instalacoes=[item], tenentes=2), 17, catalogo,
                    sorteio.magic_items(), lambda n: n, lambda: "x",
                    sorteio.draw_titled,
                )  # fmt: skip
                valores = {
                    c.nome: _answer(c, catalogo)
                    for c in opcao.abrir_campos(contexto, item)
                    if not c.opcional
                }
                trabalho = ordens.emitir(contexto, 1, item, opcao.id, valores)
                assert trabalho.dias >= 1
                resultados = eventos_bastiao.passar_dias(
                    contexto, 1, trabalho.dias, zelar=False, trabalhos_continuam=False
                )
                assert item.trabalho is None and resultados[0][1], (tipo, opcao.id)
                feitas.add(opcao.ordem)
    assert feitas - {""} == {"Coletar", "Comerciar", "Criar", "Fortalecer", "Pesquisar", "Recrutar"}


def test_every_bastion_event_can_be_resolved(catalogo, sorteaveis):
    _facilities(catalogo)
    sorteio, dado = SorteioService(sorteaveis, catalogo), random.Random(5)
    for valor in range(1, 101):
        contexto = ordens.Contexto(
            bastiao.Bastiao(
                [bastiao.abrir_especial("a", _facilities(catalogo)["biblioteca"])],
                defensores=[bastiao.Defensor("d", "Pato")],
            ),
            17, catalogo, sorteio.magic_items(), lambda n: dado.randint(1, n), lambda: "x",
            sorteio.draw_titled,
        )  # fmt: skip
        evento = eventos_bastiao.sortear_evento(contexto, 1, valor)
        while evento and evento.decisao:
            resposta = evento.opcoes[0] if evento.opcoes else "1"
            seguinte = eventos_bastiao.resolver(contexto, 1, evento, resposta)[1]
            assert evento.textos
            evento = seguinte
        assert evento is None or evento.textos


def test_items_made_in_a_bastion_have_a_description(catalogo, sorteaveis):
    itens = SorteioService(sorteaveis, catalogo).magic_items()
    assert set(itens) == set(tesouro.TEMAS)
    assert [n for tema in itens.values() for n, item in tema.items() if item.chave is None] == []


def _named_table(titulo, livro="dmg"):
    """Uma tabela pelo título, em qualquer seção ou registro. Desce nos quadros."""

    def tables(blocks):
        for block in blocks:
            if block["tipo"] == "tabela":
                yield block
            yield from tables(block.get("blocos", []))

    with BOOKS.session() as books:
        queries = (select(kind.blocos).where(kind.livro_codigo == livro) for kind in (Secao, Linha))
        blocks = (item for query in queries for item in books.scalars(query))
        found = next((t for item in blocks for t in tables(item) if t["titulo"] == titulo), None)
    if found is None:
        pytest.skip("Livro não importado")
    return [[re.sub(r"[\\*†]", "", celula) for celula in linha] for linha in found["linhas"]]


def test_travel_tables_match_the_books(catalogo):
    linhas = _named_table("Terreno de Viagem")
    terrenos = {
        nome: viagem.Terreno(
            ritmo if ritmo in viagem.RITMOS else None, encontro.replace(" x ", " × ")[:-7],
            int(forragear), int(orientar), int(procurar),
        )
        for nome, ritmo, encontro, forragear, orientar, procurar in linhas
    }  # fmt: skip
    assert terrenos == viagem.TERRENOS
    faixas = [int(linha[0].split("-")[1]) for linha in _named_table("Clima")]
    assert faixas == [maximo for maximo, _ in viagem.TEMPERATURA]
    ritmos = {a: numero(dias) for a, *_, dias in _named_table("Ritmo de Viagem", "phb")}
    assert ritmos == viagem.RITMOS
    for nome, tabela in (("Água", viagem.AGUA), ("Comida", viagem.COMIDA)):
        linhas = _named_table(f"Necessidade de {nome} por Dia", "phb")
        lido = {a: float(b.split(" ")[0].replace(",", ".")) for a, b in linhas}
        # O livro escreve a comida do Minúsculo em gramas.
        assert {a: b / 1_000 if b == 125 else b for a, b in lido.items()} == tabela


def test_chase_complications_match_the_book(catalogo):
    titulos = {"urbana": "Urbana", "natureza": "na Natureza"}
    for ambiente, nome in titulos.items():
        linhas = _named_table(f"Complicações da Perseguição {nome}")
        assert [a for a, _ in linhas] == ["1", "2", "3", "4", "5", "6", "7-12"]
        for faixa, texto in linhas[:6]:
            item = perseguicao.COMPLICACOES[ambiente][int(faixa)]
            cd = re.search(r"CD (\d+)", texto)
            assert item.cd == (int(cd[1]) if cd else 0), texto
            assert set(item.atributos) == {a for a in ATRIBUTOS if a in texto}, texto
            assert (item.custo == 3) == ("3 metros de terreno difícil" in texto), texto
            assert (item.evitar == 3) == ("use 3 metros de movimento" in texto), texto
            dano = re.search(r"\d+d\d+", texto)
            # A queda de 3 metros tem o dano no Livro do Jogador.
            assert item.dano == (dano[0] if dano else "1d6" if "cai 3 metros" in texto else "")
            assert item.tipo_dano in texto or "cai 3 metros" in texto
            assert item.cego == ("cego" in texto)
            assert item.caido == ("caído" in texto or "cai 3 metros" in texto)


def test_trap_numbers_match_the_book(catalogo):
    medidas = {(m.nivel_minimo, m.gravidade): m for m in armadilha.CONSTRUIR}
    linhas = _named_table("Construindo uma Armadilha")
    assert len(linhas) * 2 == len(medidas)
    for niveis, *numeros in linhas:
        minimo, maximo = map(int, niveis.split("-"))
        for gravidade, (ataque, cds, dano) in zip(
            (armadilha.INCOMODA, armadilha.MORTAL), (numeros[:3], numeros[3:]), strict=True
        ):
            m = medidas[minimo, gravidade]
            assert m.nivel_maximo == maximo
            assert (f"+{m.ataque}", f"{m.cd_minima}-{m.cd_maxima}") == (ataque, cds)
            assert f"{m.media} ({m.dano})" == dano


def test_settlement_sizes_match_the_book(catalogo):
    lido = {
        nome: (pessoas, int(valor.split(" ")[0].replace(".", "")))
        for nome, pessoas, valor in _named_table("Assentamentos por Tamanho")
    }
    assert lido == lugares.ASSENTAMENTOS


@pytest.mark.parametrize("tipo", ["aventura", "assentamento", "taverna", "masmorra"])
def test_generators_find_every_table(catalogo, sorteaveis, tipo):
    geradores = GeradorService(SorteioService(sorteaveis, catalogo))
    for nivel in (1, 5, 11, 17):
        for _ in range(10):
            result = geradores.generate(Gerar(tipo=tipo, nivel=nivel))
            assert all(item.texto and item.ref.livro for item in result.sugestoes)


def test_table_page_is_where_the_title_is(sorteaveis):
    paginas = {summary.titulo: summary.ref.pagina for summary, _ in sorteaveis.values()}
    assert paginas["Traços Definidores"] == 58
    assert paginas["Nomes de Tavernas"] == 59
    assert paginas["Situações de Aventura dos Níveis 1 a 4"] == 107


def test_condition_pages_and_effects_used_in_reminders(catalogo):
    with BOOKS.session() as books:
        linhas = books.scalars(select(Linha).where(Linha.categoria == "condicao"))
        condicoes = {item.chave.removeprefix(tatica.CONDICAO): item for item in linhas}
    for nome, pagina in tatica.PAGINAS.items():
        assert condicoes[nome].pagina_impressa == pagina, nome
    for nome, efeito in (tatica.ATAQUES | tatica.CONTRA).items():
        texto = str(condicoes[nome].blocos)
        for palavra in ("Vantagem", "Desvantagem", "Crítico"):
            assert palavra not in efeito or palavra in texto, (nome, palavra)

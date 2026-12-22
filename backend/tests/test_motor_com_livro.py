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
from app.models.conhecimento import Secao
from app.rules_engine.base import (
    ATRIBUTOS,
    CONJUNTO_POR_CLASSE,
    CUSTO_PONTOS,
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
from app.rules_engine.tipos import Ficha
from app.services.catalogo import CatalogoLoader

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

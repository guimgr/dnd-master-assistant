"""Truques, magias preparadas, livro de magias e invocações."""

import re

from app.rules_engine.base import (
    CONJURADORES_PLENOS,
    ESPACOS_MULTICLASSE,
    MEIO_CONJURADORES,
    normalizar,
)
from app.rules_engine.efeitos import adquirir_talento
from app.rules_engine.montagem import MUITAS, ClasseMontada, Montagem
from app.rules_engine.tipos import (
    Caracteristica,
    EspacoMagia,
    FiltroMagias,
    Opcao,
)

COLUNA_ESPACOS = "Espaços de Magia por Círculo de Magia: "
LINHA_CONJURADOR_PARCIAL = re.compile(r"^(\d+) \| (\d+) \| (.+)$", re.M)
TODAS_AS_CLASSES_DE_SEGREDOS = ["Bardo", "Clérigo", "Druida", "Mago"]
TRUQUES_DE_INVOCACAO = ("explosao-agonizante", "explosao-repulsiva", "lanca-mistica")
CONJURAR = re.compile(r"conjurar \*([^*]+)\*")


def _linha_parcial(m: Montagem) -> tuple[int, list[int]]:
    """Cavaleiro Místico e Trapaceiro Arcano têm a tabela dentro do texto da característica."""
    texto = next(
        item["texto"]
        for item in m.subclasse.dados["caracteristicas"]
        if item["nome"] == "Conjuração"
    )
    linha = next(i for i in LINHA_CONJURADOR_PARCIAL.findall(texto) if int(i[0]) == m.nivel)
    espacos = [int(valor) if valor.isdigit() else 0 for valor in linha[2].split(" | ")]
    return int(linha[1]), espacos


def espacos_de_magia(m: Montagem) -> tuple[list[EspacoMagia], EspacoMagia | None]:
    """Espaços do personagem. Com Conjuração em duas classes, os níveis se somam (p. 44-45)."""
    pacto = None
    conjuradoras = []
    for classe in m.classes:
        with m.na_classe(classe):
            espacos, de_pacto = espacos_da_classe(m)
        pacto = pacto or de_pacto
        if espacos:
            conjuradoras.append((classe, espacos))
    if len(conjuradoras) < 2:
        return (conjuradoras[0][1] if conjuradoras else []), pacto
    nivel = _nivel_de_conjurador([classe for classe, _ in conjuradoras])
    totais = ESPACOS_MULTICLASSE[nivel - 1]
    return [EspacoMagia(circulo, total) for circulo, total in enumerate(totais, 1)], pacto


def _nivel_de_conjurador(classes: list[ClasseMontada]) -> int:
    """p. 45. Interpretação: Guardião e Paladino se somam antes da metade, como no texto."""
    plenos = meios = tercos = 0
    for classe in classes:
        if classe.nome in CONJURADORES_PLENOS:
            plenos += len(classe.niveis)
        elif classe.nome in MEIO_CONJURADORES:
            meios += len(classe.niveis)
        else:
            tercos += len(classe.niveis)
    return plenos + (meios + 1) // 2 + tercos // 3


def espacos_da_classe(m: Montagem) -> tuple[list[EspacoMagia], EspacoMagia | None]:
    """Espaços pela tabela da própria classe, que também limita as magias preparadas."""
    if m.atributo_conjuracao is None:
        return [], None
    if quantidade := m.numero("Espaço de Magia"):
        return [], EspacoMagia(m.numero("Círculo de Magia"), quantidade)
    if "conjurador_parcial" in m.marcas_da_classe:
        totais = _linha_parcial(m)[1]
    else:
        totais = [m.numero(f"{COLUNA_ESPACOS}{circulo}") for circulo in range(1, 10)]
    return [EspacoMagia(n, total) for n, total in enumerate(totais, 1) if total], None


def escolher_magias(m: Montagem) -> None:
    if m.atributo_conjuracao is None:
        return
    atributo = m.atributo_conjuracao
    fonte = next(
        item
        for item in m.caracteristicas
        if item.nome in ("Conjuração", "Magia de Pacto")
        and item.chave in (m.classe.chave, m.subclasse and m.subclasse.chave)
    )
    ref = fonte.ref
    espacos, pacto = espacos_da_classe(m)
    maximo = pacto.circulo if pacto else espacos[-1].circulo
    parcial = "conjurador_parcial" in m.marcas_da_classe
    classe = "Mago" if parcial else m.classe.nome
    if parcial:
        truques = 3 if m.nivel >= 10 else 2
        preparadas = _linha_parcial(m)[0]
    else:
        truques = m.numero("Truques")
        preparadas = m.numero("Magias Preparadas")

    def ganhar(chaves: list[str], origem: str, preparo: str) -> None:
        for chave in chaves:
            m.ganhar_magia(chave, origem, atributo, preparo)

    if "descobertas_magicas" in m.marcas_da_classe:
        ganhar(
            m.escolher(
                "magias.descobertas", "magias", "Descobertas Mágicas", 2,
                magias=FiltroMagias(0, maximo, ["Clérigo", "Druida", "Mago"]), ref=ref,
                ja_tem=m.chaves_preparadas(),
            ),
            "Descobertas Mágicas", "sempre",
        )  # fmt: skip
    if truques:
        escolhidos = m.escolher(
            "magias.truques", "magias", f"Truques de {classe}", truques,
            magias=FiltroMagias(0, 0, [classe]), ref=ref, ja_tem=m.chaves_preparadas(),
        )  # fmt: skip
        ganhar(escolhidos, fonte.origem, "escolhida")

    grimorio: list[str] | None = None
    if classe == "Mago" and not parcial:
        grimorio = _livro_de_magias(m, maximo, fonte)
    classes = TODAS_AS_CLASSES_DE_SEGREDOS if "segredos_magicos" in m.marcas_da_classe else [classe]
    ajuda = "Magias de 1º círculo ou superior que você deixa prontas para conjurar."
    if grimorio is not None:
        ajuda = "Escolha entre as magias do seu livro. Pode mudar a cada Descanso Longo."
        classes = []
    ganhar(
        m.escolher(
            "magias.preparadas", "magias", "Magias preparadas", preparadas,
            magias=FiltroMagias(1, maximo, classes, chaves=grimorio), ajuda=ajuda, ref=ref,
            ja_tem=m.chaves_preparadas(),
        ),
        fonte.origem, "escolhida",
    )  # fmt: skip
    ganhar(grimorio or [], "Livro de Magias", "grimorio")


def _livro_de_magias(m: Montagem, maximo: int, fonte: Caracteristica) -> list[str]:
    ref = fonte.ref
    livro = list(
        m.escolher(
            "magias.grimorio", "magias", "Livro de Magias", 6 + 2 * (m.nivel - 1),
            magias=FiltroMagias(1, maximo, ["Mago"]),
            ajuda="Seis magias no nível 1 e mais duas a cada nível de Mago.", ref=ref,
        )
    )  # fmt: skip
    escola = next((i.split(":")[1] for i in m.marcas_da_classe if i.startswith("versado:")), None)
    if escola:
        livro += m.escolher(
            "magias.versado", "magias", f"Versado em {escola}", 2 + max(0, maximo - 2),
            magias=FiltroMagias(1, maximo, ["Mago"], [escola]), ref=m.subclasse.ref,
            ajuda="Magias da sua escola que entram no livro sem custo.", ja_tem=set(livro),
        )  # fmt: skip
    livro += m.escolher(
        "magias.grimorio-copiadas", "magias", "Magias copiadas para o livro", MUITAS,
        magias=FiltroMagias(1, maximo, ["Mago"]), opcional=True, ja_tem=set(livro),
        ajuda="Magias que você encontrou durante o jogo e copiou.", ref=ref,
    )  # fmt: skip
    atributo = m.atributo_conjuracao
    if "maestria_de_magias" in m.marcas_da_classe:
        for circulo in (1, 2):
            for chave in m.escolher(
                f"magias.maestria-{circulo}", "magias", f"Maestria de Magias: {circulo}º círculo",
                1, magias=FiltroMagias(circulo, circulo, chaves=livro, acao=True), ref=ref,
                ja_tem=m.chaves_preparadas(),
            ):  # fmt: skip
                m.ganhar_magia(chave, "Maestria de Magias", atributo)
    if "assinatura_magica" in m.marcas_da_classe:
        assinatura = next(i for i in m.caracteristicas if i.nome == "Assinatura Mágica")
        for chave in m.escolher(
            "magias.assinatura", "magias", "Assinatura Mágica", 2,
            magias=FiltroMagias(3, 3, chaves=livro), ref=assinatura.ref,
            ja_tem=m.chaves_preparadas(),
        ):  # fmt: skip
            m.ganhar_magia(chave, "Assinatura Mágica", atributo)
            nome = f"{m.catalogo.nome(chave)} sem espaço"
            m.ganhar_recurso(nome, 1, "curto", assinatura)
    return livro


def escolher_invocacoes(m: Montagem) -> None:
    """As invocações vêm depois dos truques, porque algumas dependem deles."""
    if "invocacoes" not in m.marcas_da_classe:
        return
    base = next(item for item in m.caracteristicas if item.nome == "Invocações Místicas")
    # O pré-requisito das invocações é o nível de Bruxo.
    m.nivel_atual = m.nivel
    registros = [
        item
        for item in m.catalogo.listar("opcao_classe")
        if item.dados["tipo"] == "Invocação Mística"
    ]
    selecionadas = set(m.selecionadas("classe.invocacoes"))
    truques = [item.chave for item in m.magias if item.circulo == 0 and item.origem == base.origem]
    opcoes = []
    for item in registros:
        requisito = item.dados["pre_requisito"] or ""
        motivo = m.falta_requisito(requisito)
        for outra in registros:
            citada = normalizar(outra.nome) in normalizar(requisito)
            if citada and outra.chave not in selecionadas:
                motivo = f"Requer a invocação {outra.nome}."
        if "Truque de Bruxo" in requisito and not truques:
            motivo = motivo or "Requer um truque de Bruxo que cause dano."
        if item.rejeitado:
            motivo = "Marcada como errada na Biblioteca."
        repetivel = item.chave.endswith((*TRUQUES_DE_INVOCACAO, "licoes-dos-grandes-antigos"))
        opcoes.append(
            Opcao(item.chave, item.nome, motivo is None, motivo, requisito, repetivel=repetivel)
        )
    vezes: dict[str, int] = {}
    for chave in m.escolher(
        "classe.invocacoes", "classe", base.nome, m.numero("Invocações"), opcoes, ref=base.ref
    ):
        vezes[chave] = vezes.get(chave, 0) + 1
        _aplicar_invocacao(m, chave, vezes[chave], truques)
    m.nivel_atual = m.nivel_total


def _aplicar_invocacao(m: Montagem, chave: str, vez: int, truques: list[str]) -> None:
    registro = m.catalogo.abrir(chave, "opcao_classe")
    nome, sufixo = registro.nome, chave.rsplit(":", 1)[1]
    id = m.id(f"classe.{sufixo}.{vez}")
    texto = registro.texto
    situacao = "texto"
    if sufixo in TRUQUES_DE_INVOCACAO:
        opcoes = [Opcao(item, m.catalogo.nome(item)) for item in truques]
        for escolhido in m.escolher(
            id, "classe", f"{nome}: truque de Bruxo", 1, opcoes, ref=registro.ref,
            ajuda="Precisa ser um truque que cause dano.",
        ):  # fmt: skip
            nome = f"{nome} ({m.catalogo.nome(escolhido)})"
    caracteristica = Caracteristica(
        nome, None, "Invocação Mística", chave, texto, registro.ref, situacao
    )
    m.caracteristicas.append(caracteristica)
    if sufixo == "licoes-dos-grandes-antigos":
        for talento in m.escolher(
            id, "talentos", f"{nome}: talento de Origem", 1, m.opcoes_talento(["Origem"]),
            ref=registro.ref,
        ):  # fmt: skip
            adquirir_talento(m, id, talento, nome)
    elif sufixo == "pacto-do-tomo":
        for parte, quantidade, filtro in (
            ("truques", 3, FiltroMagias(0, 0)),
            ("rituais", 2, FiltroMagias(1, 1, ritual=True)),
        ):
            for magia in m.escolher(
                f"classe.pacto-do-tomo.{parte}", "magias", f"{nome}: {parte}", quantidade,
                magias=filtro, ref=registro.ref, ja_tem=m.chaves_preparadas(),
            ):  # fmt: skip
                m.ganhar_magia(magia, nome, "Carisma")
    elif sufixo == "pacto-da-corrente":
        m.ganhar_magia("Convocar Familiar", nome, "Carisma")
    elif sufixo == "pacto-da-lamina":
        opcoes = [
            Opcao(item.chave, item.nome)
            for item in m.catalogo.listar("equipamento")
            if "Corpo a Corpo" in item.dados["tipo"]
        ]
        m.armas_de_pacto += m.escolher(
            "classe.pacto-da-lamina", "classe", f"{nome}: arma de pacto", 1, opcoes,
            ajuda="Pode mudar com uma Ação Bônus.", ref=registro.ref,
        )  # fmt: skip
    elif sufixo == "visao-da-bruxa":
        m.sentidos.append("Visão Verdadeira 9 m")
    elif sufixo == "visao-diabolica":
        m.sentidos.append("Visão Diabólica 36 m")
    if sufixo == "presente-das-profundezas":
        m.outros_deslocamentos.append("Natação")
    if citada := CONJURAR.search(texto):
        m.ganhar_magia(citada[1], nome, "Carisma")
    if sufixo not in (*TRUQUES_DE_INVOCACAO, "licoes-dos-grandes-antigos"):
        m.lidas.add((chave, nome))

"""O que cada característica muda na ficha.

Quem não tem função aqui aparece na ficha como texto, com o aviso de que não entrou nas contas.
As referências de página vêm do próprio registro do livro.
"""

import re
from collections.abc import Callable

from app.rules_engine.base import (
    ATRIBUTOS,
    ATRIBUTOS_MENTAIS,
    GANHOS_MULTICLASSE,
    IDIOMAS_COMUNS,
    IDIOMAS_RAROS,
    PERICIAS,
    phb,
)
from app.rules_engine.catalogo import Registro
from app.rules_engine.montagem import NOMES_ATRIBUTO, Montagem
from app.rules_engine.tipos import Caracteristica, FiltroMagias, Opcao

Efeito = Callable[[Montagem, Caracteristica], None]
EFEITOS: dict[tuple[str, str], tuple[str, Efeito]] = {}

NEGRITO = re.compile(r"^\*\*\*?([^*]+?)\.?\*\*\*?\.?", re.M)
# Itálico simples. Negrito e negrito com itálico são títulos, não magias.
MAGIA_CITADA = re.compile(r"(?<!\*)\*([^*]+)\*(?!\*)")
FRASES = re.compile(r"(?<=[.!?])\s+|\n+")
TABELA_MAGIAS = re.compile(r"\| Magias[^\n|]*\n((?:.+\n?)+)")
LINHA_MAGIAS = re.compile(r"^\**(\d+)\** \| (.+)$", re.M)


def efeito(chave: str, *nomes: str, situacao: str = "calculado"):
    """Associa a função às características da classe, subclasse, espécie ou talento."""

    def registrar(funcao: Efeito) -> Efeito:
        for nome in nomes:
            EFEITOS[(f"phb:{chave}", nome)] = (situacao, funcao)
        return funcao

    return registrar


def opcoes_do_texto(texto: str) -> list[Opcao]:
    """Opções escritas como parágrafos com o nome em negrito."""
    return [Opcao(nome, nome) for nome in NEGRITO.findall(texto)]


def separar_magias(texto: str) -> list[str]:
    return [nome for parte in texto.replace("*", "").split(",") if (nome := parte.strip())]


# Leitura genérica: vale para qualquer característica cujo texto siga a forma do livro.


def ler_magias(m: Montagem, c: Caracteristica, atributo: str | None) -> None:
    """Magias que a característica diz que a pessoa conhece ou tem sempre preparadas."""
    proprio = re.search(rf"({NOMES_ATRIBUTO}) é (?:o |seu )?atributo de conjuração", c.texto)
    atributo = proprio[1] if proprio else atributo
    for frase in FRASES.split(c.texto):
        sempre = re.search(r"\b(sempre|tem)\b.*preparad", frase)
        conhece = re.search(r"\b(conhece|aprende)\b.*\b(truques?|magias?)\b", frase)
        if (sempre or conhece) and not re.search("recomendad|escolha|Escolha", frase):
            for nome in MAGIA_CITADA.findall(frase):
                if m.catalogo.por_nome("magia", nome) is None:
                    continue
                m.ganhar_magia(nome, c.nome, atributo)
                m.lidas.add((c.chave, c.nome))
    # A tabela de magias da subclasse vai do cabeçalho até a próxima linha em branco.
    if tabela := TABELA_MAGIAS.search(c.texto):
        for exigido, magias in LINHA_MAGIAS.findall(tabela[1]):
            if int(exigido) <= m.nivel:
                for nome in separar_magias(magias):
                    m.ganhar_magia(nome, c.nome, atributo)
                    m.lidas.add((c.chave, c.nome))


USOS = re.compile(
    rf"número de vezes igual ao seu (Bônus de Proficiência|modificador de (?:{NOMES_ATRIBUTO}))"
)
DESCANSO = r"um Descanso (Curto ou Longo|Longo|Curto)"
USO_UNICO = re.compile(
    "|".join(
        f"{forma} {DESCANSO}"
        for forma in (
            r"não (?:pode|podendo) [^.]*?(?:novamente|deste modo)[^.]*? (?:até|antes de) completar",
            r"novamente[^.]*? após completar",
            r"(?:restaura|recupera)\w* (?:a|essa) capacidade[^.]*? (?:ao|quando) completar?",
            r"deve completar",
        )
    )
)
RECARGA = re.compile(
    r"(?:restaura|recupera)\w* (?:todos|todas|seus|a capacidade)[^.]*?"
    r"(?:completar?|quando completa) um Descanso (Curto ou Longo|Longo|Curto)"
)
NIVEL_MINIMO = re.compile(r"^(?:No|A partir do|Ao atingir o) nível (\d+) d[eo] personagem")


def ler_recurso(m: Montagem, c: Caracteristica) -> None:
    """Características com número de usos por descanso."""
    minimo = NIVEL_MINIMO.search(c.texto)
    if minimo and m.nivel_total < int(minimo[1]):
        return
    # O efeito próprio da característica já contou os usos.
    if any(item.origem == c.nome for item in m.recursos):
        return
    usos = USOS.search(c.texto)
    if usos:
        recarga = RECARGA.search(c.texto, usos.end()) or RECARGA.search(c.texto)
        if usos[1].startswith("Bônus"):
            maximo = m.bonus
        else:
            maximo = max(1, m.mod(usos[1].removeprefix("modificador de ")))
        tipo = "longo" if recarga is None or recarga[1] == "Longo" else "curto"
        m.lidas.add((c.chave, c.nome))
        m.ganhar_recurso(c.nome, maximo, tipo, c)
    elif unico := USO_UNICO.search(c.texto):
        m.lidas.add((c.chave, c.nome))
        descanso = next(filter(None, unico.groups()))
        m.ganhar_recurso(c.nome, 1, "longo" if descanso == "Longo" else "curto", c)


def ler_sentidos(m: Montagem, c: Caracteristica) -> None:
    visao = re.search(r"(?:tem|adquire) Visão no Escuro com um alcance de (\d+) metros", c.texto)
    if visao:
        soma = "o alcance aumenta em" in c.texto or "seu alcance aumenta em" in c.texto
        metros = int(visao[1])
        m.adiar(lambda: m.ganhar_visao(metros, soma=soma))
        m.lidas.add((c.chave, c.nome))
    outro = re.search(
        r"(?:tem|concede) (Visão às Cegas|Visão Verdadeira) com um alcance de (\d+) metros",
        c.texto,
    )
    if outro:
        m.sentidos.append(f"{outro[1]} {outro[2]} m")
        m.lidas.add((c.chave, c.nome))


# Classes


@efeito("classe:barbaro", "Fúria", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    detalhe = f"Dano da Fúria {m.coluna('Dano da Fúria')}"
    m.ganhar_recurso("Fúria", m.numero("Fúrias"), "curto_um", c, detalhe)


@efeito("classe:barbaro", "Defesa sem Armadura")
def _(m: Montagem, c: Caracteristica) -> None:
    m.defesas.append(("Constituição", False, c.nome, c.ref))


@efeito("classe:monge", "Defesa sem Armadura")
def _(m: Montagem, c: Caracteristica) -> None:
    m.defesas.append(("Sabedoria", True, c.nome, c.ref))


@efeito("subclasse:feiticaria-draconica", "Resiliência Dracônica")
def _(m: Montagem, c: Caracteristica) -> None:
    m.defesas.append(("Carisma", False, c.nome, c.ref))
    m.somar_em("pv", c.nome, m.nivel, c.ref)


@efeito("subclasse:colegio-da-danca", "Ginga Fascinante", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.defesas.append(("Carisma", True, c.nome, c.ref))
    m.dados["danca"] = m.coluna("Dados de Inspiração")


@efeito("classe:barbaro", "Maestria em Arma")
@efeito("classe:guardiao", "Maestria em Arma")
@efeito("classe:guerreiro", "Maestria em Arma")
@efeito("classe:ladino", "Maestria em Arma")
@efeito("classe:paladino", "Maestria em Arma")
def _maestria(m: Montagem, c: Caracteristica) -> None:
    # Quem não tem a coluna na tabela fica com dois tipos de arma em todos os níveis.
    quantidade = m.numero("Maestria em Arma") or 2
    escolher_maestria(m, "classe.maestria", quantidade, c, corpo_a_corpo="Corpo a Corpo" in c.texto)


def escolher_maestria(
    m: Montagem, id: str, quantidade: int, c: Caracteristica, *, corpo_a_corpo: bool = False
) -> None:
    opcoes = []
    for arma in m.catalogo.listar("equipamento"):
        if not arma.dados["tipo"].startswith("Armas"):
            continue
        if corpo_a_corpo and "Corpo a Corpo" not in arma.dados["tipo"]:
            continue
        motivo = None if m.proficiente(arma) else "Requer proficiência com esta arma."
        if arma.chave in m.maestrias:
            motivo = "Você já usa a maestria desta arma."
        opcoes.append(Opcao(arma.chave, arma.nome, motivo is None, motivo, arma.dados["maestria"]))
    m.maestrias += m.escolher(
        id, "proficiencias", "Maestria em armas", quantidade, opcoes,
        ajuda="Armas cuja propriedade de maestria você pode usar. Você pode trocar após um"
        " Descanso Longo.",
        ref=c.ref,
    )  # fmt: skip


@efeito("classe:barbaro", "Conhecimento Primordial", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    nomes = pericias_da_classe(m)[1]
    escolhidas = m.escolher(
        "classe.conhecimento-primordial", "proficiencias", c.nome, 1, m.opcoes_pericia(nomes),
        ref=c.ref,
    )  # fmt: skip
    m.ganhar_pericias(escolhidas, c.nome, c.ref)


def pericias_da_classe(m: Montagem) -> tuple[int, list[str]]:
    texto = m.classe.dados["pericias"]
    quantidade = int(re.search(r"\d+", texto)[0])
    nomes = [nome for nome in PERICIAS if nome in texto]
    return quantidade, nomes or list(PERICIAS)


@efeito("classe:barbaro", "Movimento Rápido")
@efeito("classe:guardiao", "Errante")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("deslocamento_sem_pesada", c.nome, 3, c.ref)
    if c.nome == "Errante":
        m.outros_deslocamentos += ["Escalada", "Natação"]


@efeito("classe:barbaro", "Campeão Primitivo")
def _(m: Montagem, c: Caracteristica) -> None:
    for atributo in ("Força", "Constituição"):
        m.aumentar(atributo, 4, 25, c.nome, c.ref)


@efeito("classe:monge", "Corpo e Mente")
def _(m: Montagem, c: Caracteristica) -> None:
    for atributo in ("Destreza", "Sabedoria"):
        m.aumentar(atributo, 4, 25, c.nome, c.ref)


@efeito("classe:bardo", "Inspiração de Bardo")
def _(m: Montagem, c: Caracteristica) -> None:
    dado = m.coluna("Dados de Inspiração").lower()
    # Fonte de Inspiração, do nível 5, devolve os usos também no Descanso Curto.
    recarga = "curto" if m.nivel >= 5 else "longo"
    m.adiar(
        lambda: m.ganhar_recurso(c.nome, max(1, m.mod("Carisma")), recarga, c, f"1{dado}")
    )


@efeito("classe:bardo", "Fonte de Inspiração", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    """A recarga já foi considerada em Inspiração de Bardo."""


@efeito("classe:bardo", "Pau pra Toda Obra")
def _(m: Montagem, c: Caracteristica) -> None:
    m.meia_proficiencia = c.ref


@efeito("classe:bardo", "Segredos Mágicos")
def _(m: Montagem, c: Caracteristica) -> None:
    m.marcas_da_classe.add("segredos_magicos")


def especialista(m: Montagem, c: Caracteristica, id: str, quantidade: int, nomes=None) -> None:
    escolhidas = m.escolher(
        id, "proficiencias", f"{c.nome}: Especialização", quantidade,
        m.opcoes_especializacao(nomes),
        ajuda="Dobra o Bônus de Proficiência na perícia.", ref=c.ref,
    )  # fmt: skip
    m.especializar(escolhidas, c.nome, c.ref)


@efeito("classe:bardo", "Especialista")
def _(m: Montagem, c: Caracteristica) -> None:
    especialista(m, c, "classe.especialista", 4 if m.nivel >= 9 else 2)


@efeito("classe:ladino", "Especialista")
def _(m: Montagem, c: Caracteristica) -> None:
    especialista(m, c, "classe.especialista", 4 if m.nivel >= 6 else 2)


@efeito("classe:guardiao", "Especialista")
def _(m: Montagem, c: Caracteristica) -> None:
    especialista(m, c, "classe.especialista", 2)


@efeito("classe:guardiao", "Explorador Hábil")
def _(m: Montagem, c: Caracteristica) -> None:
    especialista(m, c, "classe.explorador-habil", 1)
    escolher_idiomas(m, "classe.idiomas", 2, c.nome, c.ref, raros=True)


@efeito("classe:mago", "Acadêmico")
def _(m: Montagem, c: Caracteristica) -> None:
    trecho = c.texto.split("Você tem Especialização")[0]
    especialista(m, c, "classe.academico", 1, [nome for nome in PERICIAS if nome in trecho])


def escolher_idiomas(m: Montagem, id, quantidade, origem, ref, *, raros: bool) -> None:
    nomes = [*IDIOMAS_COMUNS, *(IDIOMAS_RAROS if raros else ())]
    escolhidos = m.escolher(
        id, "proficiencias", f"Idiomas ({origem})", quantidade, m.opcoes_novas(nomes, m.idiomas),
        ref=ref,
    )  # fmt: skip
    m.treinar(m.idiomas, escolhidos, origem)


@efeito("classe:ladino", "Gíria do Ladrão")
def _(m: Montagem, c: Caracteristica) -> None:
    m.treinar(m.idiomas, ["Gíria dos Ladrões"], c.nome)
    escolher_idiomas(m, "classe.idiomas", 1, c.nome, c.ref, raros=True)


@efeito("classe:druida", "Idioma Druídico")
def _(m: Montagem, c: Caracteristica) -> None:
    m.treinar(m.idiomas, ["Druídico"], c.nome)


@efeito("classe:ladino", "Ataque Furtivo", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.dados["ataque_furtivo"] = m.coluna("Ataque Furtivo")


@efeito("classe:bruxo", "Invocações Místicas", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    # Feito no fim, porque os pré-requisitos dependem dos truques e de outras invocações.
    m.marcas_da_classe.add("invocacoes")


@efeito("classe:bruxo", "Arcana Mística")
def _(m: Montagem, c: Caracteristica) -> None:
    for nivel, circulo in ((11, 6), (13, 7), (15, 8), (17, 9)):
        if m.nivel >= nivel:
            escolhidas = m.escolher(
                f"magias.arcana-{circulo}", "magias", f"{c.nome}: {circulo}º círculo", 1,
                magias=FiltroMagias(circulo, circulo, ["Bruxo"]), ref=c.ref,
            )  # fmt: skip
            for chave in escolhidas:
                m.ganhar_magia(chave, c.nome, "Carisma")
            m.ganhar_recurso(f"{c.nome} ({circulo}º círculo)", 1, "longo", c)


def escolher_opcao(m: Montagem, id: str, c: Caracteristica, etapa: str = "classe") -> str | None:
    opcoes = opcoes_do_texto(c.texto)
    return next(iter(m.escolher(id, etapa, c.nome, 1, opcoes, ref=c.ref)), None)


@efeito("classe:clerigo", "Ordem Divina")
@efeito("classe:druida", "Ordem Primal")
def _(m: Montagem, c: Caracteristica) -> None:
    opcao = escolher_opcao(m, "classe.ordem", c)
    clerigo = c.nome == "Ordem Divina"
    if opcao == "Protetor":
        m.treinar(m.armas, ["Armas Marciais"], c.nome)
        m.treinar(m.armaduras, ["Pesada" if clerigo else "Média"], c.nome)
    elif opcao:
        classe = "Clérigo" if clerigo else "Druida"
        truques(m, "magias.truque-ordem", f"{c.nome}: truque adicional", 1, [classe], c)
        for pericia in ("Arcanismo", "Religião" if clerigo else "Natureza"):
            m.adiar(
                lambda p=pericia: m.somar_em(
                    f"pericia:{p}", f"{opcao}: Sabedoria", max(1, m.mod("Sabedoria")), c.ref
                )
            )


def truques(m: Montagem, id, titulo, quantidade, classes, c, atributo: str | None = None) -> None:
    escolhidos = m.escolher(
        id, "magias", titulo, quantidade, magias=FiltroMagias(0, 0, classes), ref=c.ref,
        ja_tem=m.chaves_preparadas(),
    )  # fmt: skip
    for chave in escolhidos:
        m.ganhar_magia(chave, c.nome, atributo or m.atributo_conjuracao, "escolhida")


@efeito("classe:clerigo", "Golpes Abençoados", situacao="parcial")
@efeito("classe:druida", "Fúria Elemental", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    escolher_opcao(m, "classe.golpes", c)


@efeito("subclasse:cacador", "Presa do Caçador", "Táticas Defensivas", situacao="parcial")
@efeito("subclasse:trilha-do-coracao-selvagem", "Aspecto dos Selvagens")
def _(m: Montagem, c: Caracteristica) -> None:
    opcao = escolher_opcao(m, f"subclasse.opcao-{c.nivel}", c, "subclasse")
    if opcao == "Coruja":
        m.adiar(lambda: m.ganhar_visao(18, soma=True))
    elif opcao in ("Pantera", "Salmão"):
        m.outros_deslocamentos.append("Escalada" if opcao == "Pantera" else "Natação")


# O livro dá o total de usos na tabela da classe ou no texto. Recarga: ver tipos.Recurso.
RECURSOS_DE_CLASSE: dict[tuple[str, str], tuple[Callable[[Montagem], int], str]] = {
    ("clerigo", "Canalizar Divindade"): (lambda m: m.numero("Canalizar Divindade"), "curto_um"),
    ("paladino", "Canalizar Divindade"): (lambda m: m.numero("Canalizar Divindade"), "curto_um"),
    ("druida", "Forma Selvagem"): (lambda m: m.numero("Forma Selvagem"), "curto_um"),
    ("feiticeiro", "Feitiçaria Inata"): (lambda m: 2, "longo"),
    ("guardiao", "Inimigo Favorito"): (lambda m: m.numero("Inimigo Favorito"), "longo"),
    ("guerreiro", "Recuperar Fôlego"): (lambda m: m.numero("Recuperar Fôlego"), "curto_um"),
    ("guerreiro", "Surto de Ação"): (lambda m: 2 if m.nivel >= 17 else 1, "curto"),
    ("guerreiro", "Indomável"): (
        lambda m: 3 if m.nivel >= 17 else 2 if m.nivel >= 13 else 1, "longo",
    ),
    ("paladino", "Mãos Consagradas"): (lambda m: 5 * m.nivel, "longo"),
    ("mago", "Recuperação Arcana"): (lambda m: 1, "longo"),
}  # fmt: skip
NOMES_DE_RECURSO = {"Mãos Consagradas": "Pontos de Vida para curar"}

for (_classe, _nome), (_maximo, _recarga) in RECURSOS_DE_CLASSE.items():

    def _usar(m: Montagem, c: Caracteristica, maximo=_maximo, recarga=_recarga) -> None:
        detalhe = NOMES_DE_RECURSO.get(c.nome, "")
        m.ganhar_recurso(c.nome, maximo(m), recarga, c, detalhe)

    efeito(f"classe:{_classe}", _nome, situacao="parcial")(_usar)


@efeito("classe:feiticeiro", "Fonte de Magia", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_recurso("Pontos de Feitiçaria", m.numero("Pontos de Feitiçaria"), "longo", c)


@efeito("classe:monge", "Foco do Monge", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_recurso("Pontos de Foco", m.numero("Pontos de Foco"), "curto", c)


@efeito("classe:feiticeiro", "Metamagia", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    quantidade = 6 if m.nivel >= 17 else 4 if m.nivel >= 10 else 2
    escolher_de_classe(m, "classe.metamagia", c, "Metamagia", quantidade)


def escolher_de_classe(m, id, c, tipo: str, quantidade: int, etapa: str = "classe") -> list[str]:
    opcoes = [
        Opcao(item.chave, item.nome, detalhe=item.dados["custo"] or "")
        for item in m.catalogo.listar("opcao_classe")
        if item.dados["tipo"] == tipo
    ]
    escolhidas = m.escolher(id, etapa, c.nome, quantidade, opcoes, ref=c.ref)
    for chave in escolhidas:
        registro = m.catalogo.abrir(chave, "opcao_classe")
        m.caracteristicas.append(
            Caracteristica(registro.nome, None, tipo, chave, registro.texto, registro.ref, "texto")
        )
    return escolhidas


@efeito("classe:guerreiro", "Estilo de Luta")
@efeito("classe:paladino", "Estilo de Luta")
@efeito("classe:guardiao", "Estilo de Luta")
@efeito("subclasse:campeao", "Estilo de Luta Adicional")
def _(m: Montagem, c: Caracteristica) -> None:
    m.marcas.add("estilo_de_luta")
    adicional = c.nome.endswith("Adicional")
    id = m.id("subclasse.estilo-de-luta" if adicional else "classe.estilo-de-luta")
    opcoes = m.opcoes_talento(["Estilo de Luta"]) + opcoes_do_texto(c.texto)
    for valor in m.escolher(id, "talentos", c.nome, 1, opcoes, ref=c.ref):
        if valor.startswith("phb:"):
            adquirir_talento(m, id, valor, c.nome)
        else:
            lista = "Druida" if "Druídico" in valor else "Clérigo"
            truques(m, "magias.truques-estilo", valor, 2, [lista], c)


@efeito("classe:guerreiro", "Ataque Extra", "Dois Ataques Extras", "Três Ataques Extras")
@efeito("classe:barbaro", "Ataque Extra")
@efeito("classe:guardiao", "Ataque Extra")
@efeito("classe:monge", "Ataque Extra")
@efeito("classe:paladino", "Ataque Extra")
@efeito("subclasse:colegio-da-bravura", "Ataque Extra", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    ataques = {"Dois Ataques Extras": 3, "Três Ataques Extras": 4}.get(c.nome, 2)
    m.marcas.add(f"ataques:{ataques}")


@efeito("classe:ladino", "Mente Escorregadia")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_salvaguardas(["Sabedoria", "Carisma"], c.nome, c.ref)


@efeito("classe:monge", "Sobrevivente Disciplinado", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_salvaguardas(list(ATRIBUTOS), c.nome, c.ref)


@efeito("classe:monge", "Artes Marciais")
def _(m: Montagem, c: Caracteristica) -> None:
    m.dados["artes_marciais"] = m.coluna("Artes Marciais")


@efeito("classe:monge", "Movimento sem Armadura")
def _(m: Montagem, c: Caracteristica) -> None:
    metros = float(re.search(r"[\d,]+", m.coluna(c.nome))[0].replace(",", "."))
    m.somar_em("deslocamento_monge", c.nome, metros, c.ref)


@efeito("classe:paladino", "Aura de Proteção", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.adiar(lambda: m.somar_em("salvaguardas", c.nome, max(1, m.mod("Carisma")), c.ref))


@efeito("classe:mago", "Maestria de Magias")
def _(m: Montagem, c: Caracteristica) -> None:
    m.marcas_da_classe.add("maestria_de_magias")


@efeito("classe:mago", "Assinatura Mágica")
def _(m: Montagem, c: Caracteristica) -> None:
    m.marcas_da_classe.add("assinatura_magica")


# Conjuração


@efeito("classe:bardo", "Conjuração")
@efeito("classe:bruxo", "Magia de Pacto")
@efeito("classe:clerigo", "Conjuração")
@efeito("classe:druida", "Conjuração")
@efeito("classe:feiticeiro", "Conjuração")
@efeito("classe:guardiao", "Conjuração")
@efeito("classe:mago", "Conjuração")
@efeito("classe:paladino", "Conjuração")
@efeito("subclasse:cavaleiro-mistico", "Conjuração")
@efeito("subclasse:trapaceiro-arcano", "Conjuração")
def _(m: Montagem, c: Caracteristica) -> None:
    atributo = re.search(rf"({NOMES_ATRIBUTO}) é (?:o |seu )?atributo de conjuração", c.texto)[1]
    m.conjurar_com(atributo)
    m.conjuracoes[c.origem] = atributo
    if c.chave.startswith("phb:subclasse"):
        m.marcas_da_classe.add("conjurador_parcial")
        if "Trapaceiro" in c.origem:
            m.ganhar_magia("Mãos Mágicas", c.origem, atributo)


@efeito("subclasse:circulo-da-terra", "Magias do Círculo da Terra")
def _(m: Montagem, c: Caracteristica) -> None:
    partes = re.split(r"^Terreno (\w+)\n", c.texto, flags=re.M)[1:]
    terrenos = dict(zip(partes[::2], partes[1::2], strict=True))
    opcoes = [Opcao(nome, nome) for nome in terrenos]
    escolhido = m.escolher(
        "subclasse.terreno", "subclasse", "Terreno do Círculo da Terra", 1, opcoes,
        ajuda="Pode mudar a cada Descanso Longo.", ref=c.ref,
    )  # fmt: skip
    for terreno in escolhido:
        for nivel, magias in LINHA_MAGIAS.findall(terrenos[terreno]):
            if int(nivel) <= m.nivel:
                for nome in separar_magias(magias):
                    m.ganhar_magia(nome, c.nome, m.atributo_conjuracao)


@efeito("subclasse:abjurador", "Versado em Abjuração")
@efeito("subclasse:adivinhador", "Versado em Adivinhação")
@efeito("subclasse:evocador", "Versado em Evocação")
@efeito("subclasse:ilusionista", "Versado em Ilusão")
def _(m: Montagem, c: Caracteristica) -> None:
    m.marcas_da_classe.add(f"versado:{c.nome.removeprefix('Versado em ')}")


# Subclasses


@efeito("subclasse:colegio-da-bravura", "Treinamento Marcial", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.treinar(m.armas, ["Armas Marciais"], c.nome)
    m.treinar(m.armaduras, ["Média", "Escudo"], c.nome)


@efeito("subclasse:colegio-do-conhecimento", "Proficiências Bônus")
def _(m: Montagem, c: Caracteristica) -> None:
    escolhidas = m.escolher(
        "subclasse.pericias", "proficiencias", c.nome, 3, m.opcoes_pericia(), ref=c.ref
    )
    m.ganhar_pericias(escolhidas, c.nome, c.ref)


@efeito("subclasse:colegio-do-conhecimento", "Descobertas Mágicas")
def _(m: Montagem, c: Caracteristica) -> None:
    m.marcas_da_classe.add("descobertas_magicas")


@efeito("subclasse:assassino", "Ferramentas de Assassino")
def _(m: Montagem, c: Caracteristica) -> None:
    m.treinar(m.ferramentas, ["Kit de Disfarce", "Kit de Veneno"], c.nome)


@efeito("subclasse:combatente-da-misericordia", "Implementos de Misericórdia")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_pericias(["Intuição", "Medicina"], c.nome, c.ref)
    m.treinar(m.ferramentas, ["Kit de Herbalismo"], c.nome)


@efeito("subclasse:andarilho-feerico", "Glamour Transcendental")
def _(m: Montagem, c: Caracteristica) -> None:
    opcoes = m.opcoes_pericia(["Atuação", "Enganação", "Persuasão"])
    escolhidas = m.escolher("subclasse.pericias", "proficiencias", c.nome, 1, opcoes, ref=c.ref)
    m.ganhar_pericias(escolhidas, c.nome, c.ref)
    for pericia, atributo in PERICIAS.items():
        if atributo == "Carisma":
            m.adiar(
                lambda p=pericia: m.somar_em(
                    f"pericia:{p}", c.nome, max(1, m.mod("Sabedoria")), c.ref
                )
            )


@efeito("subclasse:vigilante-das-sombras", "Emboscador das Sombras", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.adiar(lambda: m.somar_em("iniciativa", c.nome, m.mod("Sabedoria"), c.ref))


@efeito("subclasse:vigilante-das-sombras", "Mente de Ferro")
def _(m: Montagem, c: Caracteristica) -> None:
    if "Sabedoria" not in m.salvaguardas:
        m.ganhar_salvaguardas(["Sabedoria"], c.nome, c.ref)
        return
    opcoes = [Opcao(n, n, n not in m.salvaguardas) for n in ("Carisma", "Inteligência")]
    escolhida = m.escolher("subclasse.salvaguarda", "proficiencias", c.nome, 1, opcoes, ref=c.ref)
    m.ganhar_salvaguardas(escolhida, c.nome, c.ref)


@efeito("subclasse:juramento-da-gloria", "Aura de Vivacidade", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("deslocamento", c.nome, 3, c.ref)


@efeito("subclasse:ladrao", "Andarilho de Telhados", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.outros_deslocamentos.append("Escalada")


@efeito("subclasse:mestre-da-batalha", "Estudioso da Guerra")
def _(m: Montagem, c: Caracteristica) -> None:
    escolher_ferramentas(m, "subclasse.ferramenta", 1, m.ferramentas_artesao(), c.nome, c.ref)
    escolhidas = m.escolher(
        "subclasse.pericias", "proficiencias", f"{c.nome}: perícia", 1,
        m.opcoes_pericia(pericias_da_classe(m)[1]), ref=c.ref,
    )  # fmt: skip
    m.ganhar_pericias(escolhidas, c.nome, c.ref)


@efeito("subclasse:mestre-da-batalha", "Superioridade em Combate", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    manobras = 3 + 2 * sum(m.nivel >= nivel for nivel in (7, 10, 15))
    escolher_de_classe(m, "subclasse.manobras", c, "Manobra", manobras, "subclasse")
    dados = 4 + sum(m.nivel >= nivel for nivel in (7, 15))
    dado = "d12" if m.nivel >= 18 else "d10" if m.nivel >= 10 else "d8"
    m.ganhar_recurso("Dados de Superioridade", dados, "curto", c, dado)


@efeito("subclasse:adaga-espiritual", "Poder Psiônico", situacao="parcial")
@efeito("subclasse:combatente-psiquico", "Poder Psiônico", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    linhas = re.findall(r"^(\d+) \| D(\d+) \| (\d+)$", c.texto, re.M)
    _, dado, quantidade = [linha for linha in linhas if int(linha[0]) <= m.nivel][-1]
    m.ganhar_recurso("Dados de Energia Psiônica", int(quantidade), "curto_um", c, f"d{dado}")


@efeito("subclasse:patrono-celestial", "Luz Medicinal", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_recurso(c.nome, 1 + m.nivel, "longo", c, "d6")


@efeito("subclasse:trilha-do-fanatico", "Campeão dos Deuses", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    dados = 4 + sum(m.nivel >= nivel for nivel in (6, 12, 17))
    m.ganhar_recurso(c.nome, dados, "longo", c, "d12")


@efeito("subclasse:dominio-da-luz", "Labareda Protetora Aprimorada", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    usos = max(1, m.mod("Sabedoria"))
    m.ganhar_recurso("Labareda Protetora", usos, "curto", c)


@efeito("subclasse:adivinhador", "Prodígio", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    # Prodígio Maior, do nível 14, dá um terceiro dado.
    m.ganhar_recurso(c.nome, 3 if m.nivel >= 14 else 2, "longo", c, "d20")


@efeito("subclasse:feiticaria-selvagem", "Marés do Caos", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_recurso(c.nome, 1, "longo", c)


@efeito("subclasse:combatente-psiquico", "Resguardo Mental", situacao="parcial")
@efeito("subclasse:feiticaria-aberrante", "Defesas Psíquicas", situacao="parcial")
@efeito("subclasse:patrono-o-grande-antigo", "Escudo Mental", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.resistencias.append("Psíquico")


@efeito("subclasse:patrono-celestial", "Alma Radiante", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.resistencias.append("Radiante")


@efeito("subclasse:circulo-do-mar", "Afinidade Aquática", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.outros_deslocamentos.append("Natação")


@efeito("subclasse:feiticaria-draconica", "Afinidade Elemental", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    lista = re.search(r"tipos: ([^.]+)\.", c.texto)
    opcoes = [Opcao(nome, nome) for nome in re.split(r", | ou ", lista[1])]
    m.resistencias += m.escolher("subclasse.elemento", "subclasse", c.nome, 1, opcoes, ref=c.ref)


# Espécies


def linha_da_tabela(m: Montagem, titulo: str, escolha: str) -> list[str]:
    linhas = m.especie.tabelas.get(titulo, [])
    return next((linha for linha in linhas if linha[0] == escolha), [])


def escolher_atributo_especie(m: Montagem, c: Caracteristica) -> str | None:
    opcoes = [Opcao(nome, nome) for nome in ATRIBUTOS_MENTAIS]
    escolhido = m.escolher(
        "especie.atributo", "especie", f"{c.nome}: atributo de conjuração", 1, opcoes, ref=c.ref
    )
    return next(iter(escolhido), None)


@efeito("especie:elfo", "Linhagem Élfica")
@efeito("especie:tiferino", "Legado Ínfero")
def _(m: Montagem, c: Caracteristica) -> None:
    titulo = next(iter(m.especie.tabelas))
    opcoes = [Opcao(linha[0], linha[0]) for linha in m.especie.tabelas[titulo]]
    escolhida = m.escolher("especie.linhagem", "especie", c.nome, 1, opcoes, ref=c.ref)
    atributo = escolher_atributo_especie(m, c)
    for linhagem in escolhida:
        _, inicial, nivel_3, nivel_5 = linha_da_tabela(m, titulo, linhagem)
        for nome in MAGIA_CITADA.findall(inicial):
            m.ganhar_magia(nome, linhagem, atributo)
        for nivel, texto in ((3, nivel_3), (5, nivel_5)):
            if m.nivel >= nivel:
                for nome in MAGIA_CITADA.findall(texto):
                    m.ganhar_magia(nome, linhagem, atributo)
                    m.ganhar_recurso(f"{nome} sem espaço", 1, "longo", c)
        if visao := re.search(r"Visão no Escuro aumenta para (\d+)", inicial):
            m.ganhar_visao(int(visao[1]))
        if passo := re.search(r"Deslocamento aumenta para ([\d,]+)", inicial):
            novo = float(passo[1].replace(",", "."))
            m.somar_em("deslocamento", linhagem, novo - deslocamento_base(m), c.ref)
        if dano := re.search(r"Resistência a dano (\w+)", inicial):
            m.resistencias.append(dano[1])


def deslocamento_base(m: Montagem) -> float:
    return float(re.search(r"[\d,]+", m.especie.dados["deslocamento"])[0].replace(",", "."))


@efeito("especie:elfo", "Sentidos Aguçados")
def _(m: Montagem, c: Caracteristica) -> None:
    opcoes = m.opcoes_pericia([nome for nome in PERICIAS if nome in c.texto])
    escolhida = m.escolher("especie.pericia", "especie", c.nome, 1, opcoes, ref=c.ref)
    m.ganhar_pericias(escolhida, c.nome, c.ref)


@efeito("especie:humano", "Hábil")
def _(m: Montagem, c: Caracteristica) -> None:
    escolhida = m.escolher("especie.pericia", "especie", c.nome, 1, m.opcoes_pericia(), ref=c.ref)
    m.ganhar_pericias(escolhida, c.nome, c.ref)


@efeito("especie:humano", "Versátil")
def _(m: Montagem, c: Caracteristica) -> None:
    opcoes = m.opcoes_talento(["Origem"])
    for chave in m.escolher(
        "especie.talento", "talentos", f"{c.nome}: talento de Origem", 1, opcoes, ref=c.ref
    ):
        adquirir_talento(m, "especie.talento", chave, c.nome)


@efeito("especie:humano", "Eficiente")
def _(m: Montagem, c: Caracteristica) -> None:
    m.marcas.add("inspiracao_no_descanso")


@efeito("especie:draconato", "Herança Dracônica")
def _(m: Montagem, c: Caracteristica) -> None:
    linhas = m.especie.tabelas["Herança Dracônica"]
    opcoes = [Opcao(linha[0], linha[0], detalhe=f"Dano {linha[1]}") for linha in linhas]
    for dragao in m.escolher("especie.linhagem", "especie", c.nome, 1, opcoes, ref=c.ref):
        m.resistencias.append(linha_da_tabela(m, "Herança Dracônica", dragao)[1])


@efeito("especie:draconato", "Resistência a Dano")
def _(m: Montagem, c: Caracteristica) -> None:
    """Calculada em Herança Dracônica, onde o tipo é escolhido."""


@efeito("especie:draconato", "Ataque de Sopro", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    dados = 1 + sum(m.nivel >= nivel for nivel in (5, 11, 17))
    m.adiar(
        lambda: m.ganhar_recurso(
            c.nome, m.bonus, "longo", c,
            f"{dados}d10, CD {8 + m.mod('Constituição') + m.bonus}",
        )
    )  # fmt: skip


@efeito("especie:gnomo", "Linhagem Gnômica", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    opcoes = opcoes_do_texto(c.texto)
    escolhida = m.escolher("especie.linhagem", "especie", c.nome, 1, opcoes, ref=c.ref)
    atributo = escolher_atributo_especie(m, c)
    if "Gnomo das Rochas" in escolhida:
        for nome in ("Prestidigitação Arcana", "Reparar"):
            m.ganhar_magia(nome, "Gnomo das Rochas", atributo)
    elif "Gnomo do Bosque" in escolhida:
        for nome in ("Ilusão Menor", "Falar com Animais"):
            m.ganhar_magia(nome, "Gnomo do Bosque", atributo)
        m.ganhar_recurso("Falar com Animais sem espaço", m.bonus, "longo", c)


@efeito("especie:golias", "Ancestralidade Gigante", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    opcoes = opcoes_do_texto(c.texto)
    for nome in m.escolher("especie.linhagem", "especie", c.nome, 1, opcoes, ref=c.ref):
        m.ganhar_recurso(nome, m.bonus, "longo", c)


@efeito("especie:anao", "Tenacidade Anã")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("pv", c.nome, m.nivel, c.ref)


@efeito("especie:aasimar", "Resistência Celestial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.resistencias += ["Necrótico", "Radiante"]


@efeito("especie:anao", "Resistência a Toxinas", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.resistencias.append("Venenoso")


@efeito("especie:aasimar", "Mãos Curativas", situacao="parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_recurso(c.nome, 1, "longo", c, f"{m.bonus}d4")


# Talentos


def adquirir_talento(m: Montagem, id: str, chave: str, origem: str) -> None:
    """Aplica o talento. Escolhas dele usam o identificador de quem o concedeu como prefixo."""
    talento = m.catalogo.abrir(chave, "talento")
    if talento is None:
        return
    # Um talento conta o nível do personagem, e não o da classe que o deu.
    with m.na_classe(None):
        _aplicar_talento(m, id, talento, origem)


def _aplicar_talento(m: Montagem, id: str, talento: Registro, origem: str) -> None:
    chave = talento.chave
    m.talentos.append(chave)
    situacao, aplicar = EFEITOS.get((chave, ""), ("texto", None))
    beneficios = talento.dados["beneficios"]
    aumentado = None
    for beneficio in beneficios:
        if beneficio["nome"] == "Aumento no Valor de Atributo":
            aumentado = _aumento_do_talento(m, id, talento, beneficio["texto"])
    texto = "\n\n".join(f"***{item['nome']}.*** {item['texto']}" for item in beneficios)
    caracteristica = Caracteristica(
        talento.nome, m.nivel_atual, f"Talento ({origem})", chave, texto, talento.ref,
        "parcial" if situacao == "texto" and aumentado else situacao,
    )  # fmt: skip
    m.caracteristicas.append(caracteristica)
    if chave == "phb:talento:resiliente" and aumentado:
        m.ganhar_salvaguardas([aumentado], talento.nome, talento.ref)
    ler_sentidos(m, caracteristica)
    ler_magias(m, caracteristica, aumentado)
    if aplicar:
        m.talento_atual = (id, aumentado)
        aplicar(m, caracteristica)
    if chave not in SEM_RECURSO:
        m.adiar(lambda: ler_recurso(m, caracteristica))


# O próprio efeito conta os usos, ou o limite do texto é por turno.
SEM_RECURSO = {"phb:talento:sortudo", "phb:talento:iniciado-em-magia"}


def _aumento_do_talento(m: Montagem, id: str, talento: Registro, texto: str) -> str | None:
    maximo = int(re.search(r"máximo (\d+)", texto)[1])
    nomes = [nome for nome in ATRIBUTOS if nome in texto] or list(ATRIBUTOS)
    if len(nomes) > 1:
        opcoes = []
        for nome in nomes:
            motivo = f"Já está no máximo ({maximo})." if m.valor(nome) >= maximo else None
            if talento.chave == "phb:talento:resiliente" and nome in m.salvaguardas:
                motivo = "Você já tem proficiência nesta salvaguarda."
            opcoes.append(Opcao(nome, nome, motivo is None, motivo, f"Atual: {m.valor(nome)}"))
        nomes = m.escolher(
            f"{id}.atributo", "talentos", f"{talento.nome}: +1 em um atributo", 1, opcoes,
            ref=talento.ref,
        )  # fmt: skip
    for nome in nomes:
        m.aumentar(nome, 1, maximo, talento.nome, talento.ref)
        return nome
    return None


def talento(chave: str, situacao: str = "calculado"):
    return efeito(f"talento:{chave}", "", situacao=situacao)


@talento("aumento-no-valor-de-atributo")
def _(m: Montagem, c: Caracteristica) -> None:
    opcoes = []
    for nome in ATRIBUTOS:
        cheio = m.valor(nome) >= 20
        motivo = "Já está no máximo (20)." if cheio else None
        opcoes.append(
            Opcao(nome, nome, not cheio, motivo, f"Atual: {m.valor(nome)}", repetivel=True)
        )
    for nome in m.escolher(
        f"{m.talento_atual[0]}.atributo", "talentos", f"{c.nome} (nível {m.nivel_atual})", 2,
        opcoes,
        ajuda="+1 em dois atributos, ou o mesmo atributo duas vezes para +2.",
        ref=c.ref,
    ):  # fmt: skip
        m.aumentar(nome, 1, 20, c.nome, c.ref)


@talento("alerta", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("iniciativa", c.nome, m.bonus, c.ref)


@talento("vigoroso")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("pv", c.nome, 2 * m.nivel, c.ref)


@talento("dadiva-da-fortitude", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("pv", c.nome, 40, c.ref)


@talento("velocista", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("deslocamento", c.nome, 3, c.ref)


@talento("dadiva-da-velocidade", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.somar_em("deslocamento", c.nome, 9, c.ref)


@talento("atleta", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.outros_deslocamentos.append("Escalada")


@talento("sortudo", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_recurso("Pontos de Sorte", m.bonus, "longo", c)


@talento("dadiva-da-recuperacao", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.ganhar_recurso("Recuperar Vitalidade", 10, "longo", c, "d10")


@talento("habilidoso")
def _(m: Montagem, c: Caracteristica) -> None:
    ferramentas = [
        nome
        for item in m.catalogo.listar("equipamento")
        if item.dados["tipo"] == "Ferramenta"
        for nome in (m.variantes(item.nome) or [item.nome])
    ]
    opcoes = m.opcoes_pericia() + m.opcoes_novas(ferramentas, m.ferramentas)
    escolhidas = m.escolher(
        f"{m.talento_atual[0]}.proficiencias", "talentos", f"{c.nome}: perícias ou ferramentas", 3,
        opcoes, ref=c.ref,
    )  # fmt: skip
    m.ganhar_pericias([nome for nome in escolhidas if nome in PERICIAS], c.nome, c.ref)
    m.treinar(m.ferramentas, [nome for nome in escolhidas if nome not in PERICIAS], c.nome)


def escolher_ferramentas(m: Montagem, id, quantidade, nomes, origem, ref, etapa=None) -> list[str]:
    escolhidas = m.escolher(
        id, etapa or "proficiencias", f"Ferramentas ({origem})", quantidade,
        m.opcoes_novas(nomes, m.ferramentas), ref=ref,
    )  # fmt: skip
    m.treinar(m.ferramentas, escolhidas, origem)
    return escolhidas


@talento("artifista", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    linhas = m.catalogo.abrir(c.chave, "talento").tabelas["Fabricação Rápida"]
    nomes = [linha[0] for linha in linhas]
    id = f"{m.talento_atual[0]}.ferramentas"
    escolher_ferramentas(m, id, 3, nomes, c.nome, c.ref, "talentos")


@talento("musico", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    nomes = m.variantes("Instrumento Musical")
    id = f"{m.talento_atual[0]}.ferramentas"
    escolher_ferramentas(m, id, 3, nomes, c.nome, c.ref, "talentos")


@talento("chef", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.treinar(m.ferramentas, ["Utensílios de Cozinheiro"], c.nome)


@talento("envenenador", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    m.treinar(m.ferramentas, ["Kit de Veneno"], c.nome)


@talento("analitico", "parcial")
@talento("mente-agucada", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    lista = re.search(r"seguintes perícias: ([^.]+)\.", c.texto)[1]
    opcoes = [
        Opcao(
            nome, nome, nome not in m.especializacoes,
            "Você já tem Especialização nesta perícia." if nome in m.especializacoes else None,
            "Ganha Especialização" if nome in m.pericias else "Ganha proficiência",
        )
        for nome in PERICIAS
        if nome in lista
    ]  # fmt: skip
    for nome in m.escolher(
        f"{m.talento_atual[0]}.pericia", "talentos", f"{c.nome}: perícia", 1, opcoes, ref=c.ref
    ):
        if nome in m.pericias:
            m.especializar([nome], c.nome, c.ref)
        else:
            m.ganhar_pericias([nome], c.nome, c.ref)


@talento("especialista-em-pericia")
@talento("dadiva-da-proficiencia-em-pericia")
def _(m: Montagem, c: Caracteristica) -> None:
    id = m.talento_atual[0]
    if c.chave.endswith("especialista-em-pericia"):
        novas = m.escolher(
            f"{id}.pericia", "talentos", f"{c.nome}: perícia", 1, m.opcoes_pericia(), ref=c.ref
        )
    else:
        novas = list(PERICIAS)
    m.ganhar_pericias(novas, c.nome, c.ref)
    dobradas = m.escolher(
        f"{id}.especializacao", "talentos", f"{c.nome}: Especialização", 1,
        m.opcoes_especializacao(), ref=c.ref,
    )  # fmt: skip
    m.especializar(dobradas, c.nome, c.ref)


@talento("especialista-em-armaduras-leves")
@talento("especialista-em-armaduras-medias")
@talento("especialista-em-armaduras-pesadas")
def _(m: Montagem, c: Caracteristica) -> None:
    tipo = {"leves": ["Leve", "Escudo"], "medias": ["Média"], "pesadas": ["Pesada"]}
    m.treinar(m.armaduras, tipo[c.chave.rsplit("-", 1)[1]], c.nome)


@talento("treinamento-com-armas-marciais")
def _(m: Montagem, c: Caracteristica) -> None:
    m.treinar(m.armas, ["Armas Marciais"], c.nome)


@talento("mestre-das-armas")
def _(m: Montagem, c: Caracteristica) -> None:
    escolher_maestria(m, f"{m.talento_atual[0]}.maestria", 1, c)


@talento("mestre-em-armaduras-medias")
@talento("defensivo")
@talento("arquearia")
@talento("duelismo")
@talento("combate-com-armas-de-arremesso")
@talento("combate-desarmado", "parcial")
@talento("valentao-de-taverna", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    """Aplicado no cálculo da CA e dos ataques."""


@talento("iniciado-em-magia")
def _(m: Montagem, c: Caracteristica) -> None:
    id = m.talento_atual[0]
    lista = m.lista_do_antecedente if id == "antecedente.talento" else None
    if lista is None:
        opcoes = [Opcao(nome, nome) for nome in ("Clérigo", "Druida", "Mago")]
        lista = next(iter(m.escolher(
            f"{id}.lista", "talentos", f"{c.nome}: lista de magias", 1, opcoes, ref=c.ref
        )), None)  # fmt: skip
    opcoes = [Opcao(nome, nome) for nome in ATRIBUTOS_MENTAIS]
    atributo = next(iter(m.escolher(
        f"{id}.atributo", "talentos", f"{c.nome}: atributo de conjuração", 1, opcoes, ref=c.ref
    )), None)  # fmt: skip
    if lista is None:
        return
    origem = f"{c.nome} ({lista})"
    if atributo:
        m.conjuracoes[origem] = atributo
    for sufixo, circulo, quantidade, titulo in (
        ("truques", 0, 2, "dois truques"), ("magia", 1, 1, "magia de 1º círculo"),
    ):  # fmt: skip
        for chave in m.escolher(
            f"{id}.{sufixo}", "magias", f"{origem}: {titulo}", quantidade,
            magias=FiltroMagias(circulo, circulo, [lista]), ref=c.ref,
            ja_tem=m.chaves_preparadas(),
        ):  # fmt: skip
            m.ganhar_magia(chave, origem, atributo)
            if circulo:
                m.ganhar_recurso(f"{m.catalogo.nome(chave)} sem espaço", 1, "longo", c)


@talento("tocado-pelas-sombras")
@talento("tocado-por-fadas")
def _(m: Montagem, c: Caracteristica) -> None:
    id, atributo = m.talento_atual
    sombras = "sombras" in c.chave
    escolas = ["Ilusão", "Necromancia"] if sombras else ["Adivinhação", "Encantamento"]
    fixa = "Invisibilidade" if sombras else "Passo Nebuloso"
    escolhidas = m.escolher(
        f"{id}.magia", "magias", f"{c.nome}: magia de 1º círculo", 1,
        magias=FiltroMagias(1, 1, escolas=escolas), ref=c.ref, ja_tem=m.chaves_preparadas(),
    )  # fmt: skip
    if atributo:
        m.conjuracoes[c.nome] = atributo
    for nome in [fixa, *(m.catalogo.nome(chave) for chave in escolhidas)]:
        m.ganhar_magia(nome, c.nome, atributo)
        m.ganhar_recurso(f"{nome} sem espaço", 1, "longo", c)


@talento("conjurador-ritualista", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    id, atributo = m.talento_atual
    for chave in m.escolher(
        f"{id}.magias", "magias", f"{c.nome}: Rituais", m.bonus,
        magias=FiltroMagias(1, 1, ritual=True), ref=c.ref, ja_tem=m.chaves_preparadas(),
    ):  # fmt: skip
        m.ganhar_magia(chave, c.nome, atributo)


@talento("dadiva-da-resistencia-a-energia", "parcial")
def _(m: Montagem, c: Caracteristica) -> None:
    lista = re.search(r"à sua escolha: ([^.]+)\.", c.texto)[1]
    opcoes = [Opcao(nome, nome) for nome in re.split(r", | ou ", lista)]
    m.resistencias += m.escolher(
        f"{m.talento_atual[0]}.resistencias", "talentos", f"{c.nome}: tipos de dano", 2, opcoes,
        ajuda="Pode mudar a cada Descanso Longo.", ref=c.ref,
    )  # fmt: skip


def treinos_da_classe(m: Montagem) -> None:
    """Armas, armaduras e ferramentas da tabela Traços Básicos."""
    dados, origem = m.classe.dados, m.classe.nome
    armas = dados["armas"]
    m.treinar(m.armas, ["Armas Simples"], origem)
    if "Marciais" in armas:
        nome = "Armas Marciais"
        if "Acuidade" in armas:
            nome += " com Acuidade ou Leve"
        elif "Leve" in armas:
            nome += " com Leve"
        m.treinar(m.armas, [nome], origem)
    for nome, busca in (("Leve", "Leve"), ("Média", "Média"), ("Pesada", "Pesada"),
                        ("Escudo", "Escudo")):  # fmt: skip
        if busca in dados["armaduras"]:
            m.treinar(m.armaduras, [nome], origem)
    ferramentas = dados["ferramentas"]
    if not ferramentas:
        return
    if not ferramentas.startswith("Escolha"):
        m.treinar(m.ferramentas, [ferramentas], origem)
        return
    nomes = m.variantes("Instrumento Musical")
    if "Artesão" in ferramentas:
        nomes = m.ferramentas_artesao() + nomes
    numero = re.search(r"\d+", ferramentas.split("(")[0])
    quantidade = int(numero[0]) if numero else 1
    escolher_ferramentas(m, "classe.ferramentas", quantidade, nomes, origem, m.classe.ref)


def treinos_multiclasse(m: Montagem) -> None:
    """p. 44: quem entra depois na classe ganha só parte das proficiências dela."""
    classe = m.classe
    ganhos = GANHOS_MULTICLASSE.get(classe.nome)
    if ganhos is None:
        return
    ref = phb(ganhos.pagina)
    m.treinar(m.armas, list(ganhos.armas), classe.nome)
    m.treinar(m.armaduras, list(ganhos.armaduras), classe.nome)
    m.treinar(m.ferramentas, list(ganhos.ferramentas), classe.nome)
    if ganhos.pericias:
        escolhidas = m.escolher(
            "classe.pericias", "proficiencias", f"Perícia de {classe.nome}", ganhos.pericias,
            m.opcoes_pericia(pericias_da_classe(m)[1]), ref=ref,
        )  # fmt: skip
        m.ganhar_pericias(escolhidas, classe.nome, ref)
    if ganhos.instrumentos:
        nomes = m.variantes("Instrumento Musical")
        escolher_ferramentas(m, "classe.ferramentas", ganhos.instrumentos, nomes, classe.nome, ref)

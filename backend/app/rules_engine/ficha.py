"""Transforma as escolhas da pessoa em uma ficha com todos os números e a origem de cada um."""

import re
from dataclasses import replace

from app.rules_engine.base import (
    ATRIBUTOS,
    CONJUNTO_PADRAO,
    CONJUNTO_POR_CLASSE,
    CUSTO_PONTOS,
    PERICIAS,
    PONTOS_DISPONIVEIS,
    XP_POR_NIVEL,
    Parcela,
    Resultado,
    phb,
    somar,
)
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.combate import classe_armadura, listar_ataques, vestimenta
from app.rules_engine.efeitos import (
    EFEITOS,
    adquirir_talento,
    escolher_ferramentas,
    escolher_idiomas,
    ler_magias,
    ler_recurso,
    ler_sentidos,
    pericias_da_classe,
    treinos_da_classe,
)
from app.rules_engine.equipamento import opcoes_de_pacote, peso_kg
from app.rules_engine.magias import escolher_invocacoes, escolher_magias, espacos_de_magia
from app.rules_engine.montagem import Montagem
from app.rules_engine.tipos import (
    AtributoFicha,
    Calculo,
    Caracteristica,
    Conjuracao,
    Ficha,
    Opcao,
    Pendencia,
    PericiaFicha,
)

NIVEL_SUBCLASSE = 3
# Características que só anunciam uma escolha feita em outro lugar.
GANHA_TALENTO = re.compile(r"Aumento no Valor de Atributo|Dádiva Épica")
SO_ANUNCIO = re.compile(rf"^({GANHA_TALENTO.pattern}|Subclasse d|Característica d)")


def calcular(ficha: Ficha, catalogo: Catalogo, exaustao: int = 0) -> Calculo:
    m = montar(ficha, catalogo)
    return _derivar(m, exaustao)


def montar(ficha: Ficha, catalogo: Catalogo) -> Montagem:
    m = Montagem(ficha, catalogo)
    _conferir_atributos(m)
    _antecedente(m)
    _especie(m)
    _classe(m)
    escolher_idiomas(m, "idiomas", 2, "todos os personagens", phb(37), raros=False)
    escolher_magias(m)
    escolher_invocacoes(m)
    # O ajuste de atributo entra antes das contas que usam modificadores.
    for nome in ATRIBUTOS:
        m.atributos[nome] += m.ajustes(f"atributo:{nome}")
    for concluir in m.ao_final:
        concluir()
    m.caracteristicas = [
        replace(item, situacao="parcial")
        if item.situacao == "texto" and (item.chave, item.nome) in m.lidas
        else item
        for item in m.caracteristicas
    ]
    if not ficha.equipamento_recebido and (m.classe or m.antecedente):
        m.pendencias.append(
            Pendencia("equipamento", "Escolha os pacotes e receba o equipamento inicial.")
        )
    return m


# Atributos: Livro do Jogador, p. 38


def _conferir_atributos(m: Montagem) -> None:
    valores = m.ficha.atributos
    faltam = [nome for nome in ATRIBUTOS if not valores.get(nome)]

    def avisar(texto: str) -> None:
        m.pendencias.append(Pendencia("atributos", texto))

    if faltam:
        avisar(f"Falta definir: {', '.join(faltam)}.")
        return
    lista = sorted((valores[nome] for nome in ATRIBUTOS), reverse=True)
    metodo = m.ficha.metodo_atributos
    if metodo == "padrao" and tuple(lista) != CONJUNTO_PADRAO:
        avisar("O conjunto padrão usa 15, 14, 13, 12, 10 e 8, uma vez cada.")
    elif metodo == "pontos":
        fora = [nome for nome in ATRIBUTOS if valores[nome] not in CUSTO_PONTOS]
        if fora:
            avisar(f"Na compra de pontos os valores vão de 8 a 15. Ajuste: {', '.join(fora)}.")
            return
        gasto = sum(CUSTO_PONTOS[valor] for valor in lista)
        if gasto > PONTOS_DISPONIVEIS:
            avisar(f"Você gastou {gasto} pontos. O limite é {PONTOS_DISPONIVEIS}.")
        elif gasto < PONTOS_DISPONIVEIS:
            avisar(f"Ainda há {PONTOS_DISPONIVEIS - gasto} pontos para distribuir.")
    elif metodo == "rolagem" and lista != sorted(m.ficha.rolagens, reverse=True):
        avisar("Os valores precisam ser os seis resultados jogados, uma vez cada.")


# Origem


def _antecedente(m: Montagem) -> None:
    origem = m.antecedente
    if origem is None:
        m.pendencias.append(Pendencia("antecedente", "Escolha um antecedente."))
        return
    dados, ref, nome = origem.dados, origem.ref, origem.nome
    trio = dados["atributos"]
    opcoes = [
        Opcao(f"{maior}+2,{menor}+1", f"+2 {maior} e +1 {menor}")
        for maior in trio
        for menor in trio
        if maior != menor
    ]
    opcoes.append(Opcao(",".join(f"{item}+1" for item in trio), f"+1 em {', '.join(trio)}"))
    for valor in m.escolher(
        "antecedente.atributos", "antecedente", "Aumentos do antecedente", 1, opcoes, ref=ref
    ):
        for parte in valor.split(","):
            atributo, quanto = parte.split("+")
            m.aumentar(atributo, int(quanto), 20, nome, ref)
    m.ganhar_pericias(dados["pericias"], nome, ref)

    texto = dados["ferramentas"]
    if not texto.startswith("Escolha"):
        m.treinar(m.ferramentas, [texto], nome)
    else:
        if "Artesão" in texto:
            nomes = m.ferramentas_artesao()
        else:
            nomes = m.variantes("Instrumento Musical" if "Instrumento" in texto else "Kit de Jogos")
        escolher_ferramentas(m, "antecedente.ferramenta", 1, nomes, nome, ref, "antecedente")

    talento, _, lista = dados["talento"].partition(" (")
    m.lista_do_antecedente = lista.rstrip(")") or None
    registro = m.catalogo.por_nome("talento", talento)
    if registro:
        adquirir_talento(m, "antecedente.talento", registro.chave, nome)
    m.escolher(
        "antecedente.equipamento", "equipamento", f"Equipamento do antecedente ({nome})", 1,
        opcoes_de_pacote(dados["equipamento"]), ref=ref, opcional=m.ficha.equipamento_recebido,
    )  # fmt: skip


def _especie(m: Montagem) -> None:
    especie = m.especie
    if especie is None:
        m.pendencias.append(Pendencia("especie", "Escolha uma espécie."))
        return
    texto = especie.dados["tamanho"]
    if " ou Pequeno" in texto:
        opcoes = [Opcao("Médio", "Médio"), Opcao("Pequeno", "Pequeno")]
        escolhido = m.escolher("especie.tamanho", "especie", "Tamanho", 1, opcoes, ref=especie.ref)
        m.tamanho = next(iter(escolhido), None)
    else:
        m.tamanho = texto.split(" ")[0]
    for traco in especie.dados["tracos"]:
        _ganhar_caracteristica(m, especie, traco["nome"], traco["texto"], None)


# Classe, nível a nível


def _classe(m: Montagem) -> None:
    classe = m.classe
    if classe is None:
        m.pendencias.append(Pendencia("classe", "Escolha uma classe."))
        return
    m.ganhar_salvaguardas(classe.dados["salvaguardas"], classe.nome, classe.ref)
    treinos_da_classe(m)
    quantidade, nomes = pericias_da_classe(m)
    escolhidas = m.escolher(
        "classe.pericias", "proficiencias", f"Perícias de {classe.nome}", quantidade,
        m.opcoes_pericia(nomes), ref=classe.ref,
    )  # fmt: skip
    m.ganhar_pericias(escolhidas, classe.nome, classe.ref)
    m.escolher(
        "classe.equipamento", "equipamento", f"Equipamento de {classe.nome}", 1,
        opcoes_de_pacote(classe.dados["equipamento_inicial"]), ref=classe.ref,
        opcional=m.ficha.equipamento_recebido,
    )  # fmt: skip
    _abrir_subclasse(m)
    for nivel in range(1, m.nivel + 1):
        m.nivel_atual = nivel
        for registro in filter(None, (classe, m.subclasse)):
            for item in registro.dados["caracteristicas"]:
                if item["nivel"] == nivel and not SO_ANUNCIO.match(item["nome"]):
                    _ganhar_caracteristica(m, registro, item["nome"], item["texto"], nivel)
        marcos = m.coluna("Características", "Características de Classe", nivel=nivel)
        if GANHA_TALENTO.search(marcos):
            id = f"nivel.{nivel}.talento"
            for chave in m.escolher(
                id, "talentos", f"Talento do nível {nivel}", 1, m.opcoes_talento(),
                ajuda="Aumento no Valor de Atributo ou outro talento cujos pré-requisitos você"
                " cumpra.",
                ref=classe.ref,
            ):  # fmt: skip
                adquirir_talento(m, id, chave, f"nível {nivel}")


def _abrir_subclasse(m: Montagem) -> None:
    if m.nivel < NIVEL_SUBCLASSE:
        return
    subclasse = m.catalogo.abrir(m.ficha.subclasse, "subclasse")
    if subclasse is None:
        m.pendencias.append(Pendencia("classe", f"Escolha uma subclasse de {m.classe.nome}."))
    elif subclasse.dados["classe"] != m.classe.nome:
        m.pendencias.append(
            Pendencia("classe", f"{subclasse.nome} não é uma subclasse de {m.classe.nome}.")
        )
    else:
        m.subclasse = subclasse


def _ganhar_caracteristica(
    m: Montagem, registro: Registro, nome: str, texto: str, nivel: int | None
) -> None:
    situacao, aplicar = EFEITOS.get((registro.chave, nome), ("texto", None))
    pagina = registro.paginas.get(nome)
    ref = replace(registro.ref, pagina=pagina) if pagina else registro.ref
    c = Caracteristica(nome, nivel, registro.nome, registro.chave, texto, ref, situacao)
    m.caracteristicas.append(c)
    if aplicar:
        aplicar(m, c)
    if nome in ("Conjuração", "Magia de Pacto"):
        return
    ler_sentidos(m, c)
    if not registro.chave.endswith("circulo-da-terra") or "Terreno" not in texto:
        ler_magias(m, c, m.atributo_conjuracao)
    m.ao_final.append(lambda: ler_recurso(m, c))


# Números finais


def _derivar(m: Montagem, exaustao: int) -> Calculo:
    ficha = m.ficha
    alertas: list[str] = []

    bonus = Parcela("Bônus de Proficiência", m.bonus, phb(13))
    veste = vestimenta(m, alertas)
    if exaustao:
        alertas.append(
            f"Exaustão {exaustao}: −{2 * exaustao} em todos os Testes de D20 e"
            f" −{_metros(1.5 * exaustao)} m de deslocamento."
        )

    atributos = []
    for nome in ATRIBUTOS:
        parcelas = [Parcela(nome, m.mod(nome), phb(10))]
        if fonte := m.salvaguardas.get(nome):
            parcelas.append(Parcela(f"Proficiência ({fonte[0]})", m.bonus, fonte[1]))
        parcelas += m.bonus_parcelas.get("salvaguardas", [])
        parcelas += m.ajustes("salvaguardas") + m.ajustes(f"salvaguarda:{nome}")
        atributos.append(
            AtributoFicha(
                nome, somar(m.atributos[nome]), m.mod(nome), somar(parcelas), fonte is not None
            )
        )
    pericias = [_pericia(m, nome) for nome in PERICIAS]
    percepcao = next(item for item in pericias if item.nome == "Percepção")

    inicial = [Parcela("Destreza", m.mod("Destreza"), phb(40))]
    iniciativa = somar(inicial + m.bonus_parcelas.get("iniciativa", []) + m.ajustes("iniciativa"))

    conjuracoes = dict(m.conjuracoes)
    for magia in m.magias:
        if magia.atributo and magia.atributo not in conjuracoes.values():
            conjuracoes[magia.origem] = magia.atributo
    espacos, pacto = espacos_de_magia(m)
    peso = sum(
        peso_kg(m.catalogo.abrir(item.chave, "equipamento")) * item.quantidade
        for item in ficha.inventario
    )
    # p. 364. Porte Poderoso, do Golias, conta como um tamanho maior.
    maior = any(item.nome == "Porte Poderoso" for item in m.caracteristicas)
    capacidade = m.valor("Força") * (13.5 if maior else 7)
    if peso > capacidade:
        alertas.append("Você carrega mais do que a sua capacidade de carga.")
    sentidos = [f"Visão no Escuro {m.visao_escuro} m"] if m.visao_escuro else []
    proximo = XP_POR_NIVEL[m.nivel] if m.nivel < 20 else None
    return Calculo(
        nivel=m.nivel,
        xp_minimo=XP_POR_NIVEL[m.nivel - 1],
        xp_proximo=proximo,
        classe=m.classe and m.classe.nome,
        subclasse=m.subclasse and m.subclasse.nome,
        especie=m.especie and m.especie.nome,
        antecedente=m.antecedente and m.antecedente.nome,
        tamanho=m.tamanho,
        bonus_proficiencia=Resultado(m.bonus, [bonus]),
        atributos=atributos,
        pericias=pericias,
        percepcao_passiva=somar(
            [
                Parcela("Base", 10, phb(372)),
                Parcela("Sabedoria (Percepção)", percepcao.total.valor),
                *m.ajustes("percepcao_passiva"),
            ]
        ),
        pontos_vida=_pontos_vida(m),
        dado_vida=m.classe and m.classe.dados["dado_vida"],
        classe_armadura=classe_armadura(m, veste),
        iniciativa=iniciativa,
        deslocamento=_deslocamento(m, veste, exaustao),
        outros_deslocamentos=list(dict.fromkeys(m.outros_deslocamentos)),
        sentidos=sentidos + m.sentidos,
        resistencias=list(dict.fromkeys(m.resistencias)),
        ataques=listar_ataques(m, veste),
        ataques_por_acao=max(
            (int(i.split(":")[1]) for i in m.marcas if i.startswith("ataques:")), default=1
        ),
        conjuracoes=[_conjuracao(m, nome, item) for nome, item in conjuracoes.items()],
        espacos=espacos,
        pacto=pacto,
        magias=sorted(m.magias, key=lambda item: (item.circulo or 0, item.nome)),
        recursos=m.recursos,
        armas=m.armas,
        armaduras=m.armaduras,
        ferramentas=m.ferramentas,
        idiomas=m.idiomas,
        caracteristicas=m.caracteristicas,
        peso=round(peso, 2),
        capacidade_carga=capacidade,
        alertas=alertas,
        sugestao_atributos=_sugestao(m),
        escolhas=m.escolhas,
        pendencias=m.pendencias,
        inspiracao_no_descanso="inspiracao_no_descanso" in m.marcas,
    )


def _metros(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def _sugestao(m: Montagem) -> dict[str, int] | None:
    valores = CONJUNTO_POR_CLASSE.get(m.classe.nome) if m.classe else None
    return dict(zip(ATRIBUTOS, valores, strict=True)) if valores else None


def _pericia(m: Montagem, nome: str) -> PericiaFicha:
    atributo = PERICIAS[nome]
    parcelas = [Parcela(atributo, m.mod(atributo), phb(13))]
    grau = "nenhuma"
    if fonte := m.pericias.get(nome):
        grau = "proficiente"
        parcelas.append(Parcela(f"Proficiência ({fonte[0]})", m.bonus, fonte[1]))
        if dobro := m.especializacoes.get(nome):
            grau = "especialista"
            parcelas.append(Parcela(f"Especialização ({dobro[0]})", m.bonus, dobro[1]))
    elif m.meia_proficiencia:
        grau = "metade"
        parcelas.append(Parcela("Pau pra Toda Obra", m.bonus // 2, m.meia_proficiencia))
    parcelas += m.bonus_parcelas.get(f"pericia:{nome}", [])
    parcelas += m.ajustes("pericias") + m.ajustes(f"pericia:{nome}")
    return PericiaFicha(nome, atributo, somar(parcelas), grau)


def _pontos_vida(m: Montagem) -> Resultado:
    """p. 40 e 42. Cada nível soma pelo menos 1 Ponto de Vida."""
    if m.classe is None:
        return Resultado(0, [])
    dado, constituicao = m.classe.dados["dado_vida"], m.mod("Constituição")
    fixo = dado // 2 + 1
    parcelas = [Parcela(f"Nível 1: d{dado} cheio", dado, phb(40))]
    ganhos = []
    rolados = 0
    for nivel in range(2, m.nivel + 1):
        rolagem = m.ficha.pv_rolados.get(str(nivel))
        rolados += rolagem is not None
        ganhos.append(rolagem or fixo)
    if ganhos:
        nome = f"Níveis 2 a {m.nivel}" if m.nivel > 2 else "Nível 2"
        modo = "jogados" if rolados == len(ganhos) else "fixo e jogados" if rolados else "fixo"
        parcelas.append(Parcela(f"{nome} ({modo})", sum(ganhos), phb(42)))
    parcelas.append(Parcela(f"Constituição × {m.nivel}", constituicao * m.nivel, phb(42)))
    minimo = sum(max(0, 1 - ganho - constituicao) for ganho in ganhos)
    parcelas.append(Parcela("Mínimo de 1 por nível", minimo, phb(42)))
    parcelas += m.bonus_parcelas.get("pv", []) + m.ajustes("pv")
    total = somar(parcelas)
    return total if total.valor >= 1 else Resultado(1, total.parcelas)


def _deslocamento(m: Montagem, veste, exaustao: int) -> Resultado:
    if m.especie is None:
        base = Parcela("Sem espécie", 0)
    else:
        texto = re.search(r"[\d,]+", m.especie.dados["deslocamento"])[0]
        base = Parcela(m.especie.nome, float(texto.replace(",", ".")), m.especie.ref)
    parcelas = [base, *m.bonus_parcelas.get("deslocamento", [])]
    armadura = veste.armadura
    if armadura is None or "Pesada" not in armadura.dados["tipo"]:
        parcelas += m.bonus_parcelas.get("deslocamento_sem_pesada", [])
    if armadura is None and not veste.escudo:
        parcelas += m.bonus_parcelas.get("deslocamento_monge", [])
    if armadura and m.valor("Força") < (armadura.dados["forca_minima"] or 0):
        minimo = armadura.dados["forca_minima"]
        parcelas.append(Parcela(f"{armadura.nome} exige Força {minimo}", -3, phb(219)))
    parcelas.append(Parcela("Exaustão", -1.5 * exaustao, phb(368)))
    total = somar(parcelas + m.ajustes("deslocamento"))
    return total if total.valor >= 0 else Resultado(0, total.parcelas)


def _conjuracao(m: Montagem, origem: str, atributo: str) -> Conjuracao:
    comuns = [
        Parcela(atributo, m.mod(atributo), phb(40)),
        Parcela("Bônus de Proficiência", m.bonus, phb(40)),
    ]
    return Conjuracao(
        origem,
        atributo,
        somar([Parcela("Base", 8, phb(40)), *comuns, *m.ajustes("cd_magia")]),
        somar([*comuns, *m.ajustes("ataque_magia")]),
    )

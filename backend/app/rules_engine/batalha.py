"""Combate por turnos. O estado é o resultado de aplicar, em ordem, os eventos gravados.

Livro do Jogador: ordem de combate (p. 23-24), dano, cura e morte (p. 28-29), Concentração (p. 364),
Incapacitado (p. 369) e Reação (p. 374).
"""

from collections.abc import Callable, Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass, field, fields
from typing import Any

from app.rules_engine import estado as jogo
from app.rules_engine.tipos import Estado

# p. 377, tabela Tipos de Dano
TIPOS_DE_DANO = (
    "Ácido", "Contundente", "Cortante", "Elétrico", "Energético", "Gélido", "Ígneo", "Necrótico",
    "Perfurante", "Psíquico", "Radiante", "Trovejante", "Venenoso",
)  # fmt: skip

# p. 363-372: condições que incluem Incapacitado, que interrompe a Concentração.
INCAPACITANTES = {
    f"phb:condicao:{nome}"
    for nome in ("atordoado", "incapacitado", "inconsciente", "paralisado", "petrificado")
}
# Campos que pertencem à ficha do personagem e voltam para ela depois de cada evento.
CAMPOS_DO_ESTADO = (
    "pv_atual", "pv_temporarios", "sucessos_morte", "falhas_morte", "morto", "exaustao",
    "concentracao",
)  # fmt: skip


class EventoInvalido(ValueError):
    pass


@dataclass
class Efeito:
    """Condição do livro ou efeito escrito pela pessoa."""

    id: str
    nome: str
    chave: str | None = None
    # Quantas vezes o momento ainda precisa chegar. Vazio: até alguém tirar.
    rodadas: int | None = None
    momento: str = "fim"
    # De quem é o turno que conta o prazo.
    de: str | None = None


@dataclass
class Contador:
    """Usos de uma habilidade. O que cada uma faz fica na descrição dela."""

    nome: str
    total: int
    gasto: int = 0
    # turno: volta no início do turno de quem usa. manual: a pessoa devolve.
    volta: str = "manual"


@dataclass
class Acao:
    nome: str
    texto: str
    secao: str = "Ações"


@dataclass
class Combatente:
    id: str
    nome: str
    # grupo ou inimigos
    lado: str
    pv_maximo: int
    pv_atual: int
    classe_armadura: int
    personagem_id: str | None = None
    # Registro do livro ou criatura gravada pela pessoa.
    chave: str | None = None
    # Criaturas com o mesmo valor jogam uma só Iniciativa (p. 23).
    especie: str = ""
    nivel: int | None = None
    xp: int = 0
    nivel_desafio: str = ""
    bonus_iniciativa: int = 0
    iniciativa: int | None = None
    pv_temporarios: int = 0
    # p. 28: monstro morre com 0 PV, a menos que o mestre o trate como personagem.
    cai_inconsciente: bool = False
    sucessos_morte: int = 0
    falhas_morte: int = 0
    morto: bool = False
    exaustao: int = 0
    concentracao: str | None = None
    efeitos: list[Efeito] = field(default_factory=list)
    resistencias: list[str] = field(default_factory=list)
    vulnerabilidades: list[str] = field(default_factory=list)
    imunidades: list[str] = field(default_factory=list)
    contadores: list[Contador] = field(default_factory=list)
    acoes: list[Acao] = field(default_factory=list)
    deslocamento: str = ""
    detalhes: str = ""
    notas: str = ""
    acao_usada: bool = False
    acao_bonus_usada: bool = False
    reacao_usada: bool = False

    @property
    def ativo(self) -> bool:
        return not self.morto


@dataclass
class Batalha:
    # preparacao, andamento ou encerrado
    situacao: str = "preparacao"
    rodada: int = 0
    vez: str | None = None
    combatentes: list[Combatente] = field(default_factory=list)
    # Quem já tem Iniciativa, do primeiro ao último.
    ordem: list[str] = field(default_factory=list)

    def achar(self, id: str) -> Combatente:
        for combatente in self.combatentes:
            if combatente.id == id:
                return combatente
        raise EventoInvalido("Este combatente não está no combate.")


@dataclass
class Acontecido:
    """O que um evento fez, para o histórico, e o que a mesa precisa resolver agora."""

    linhas: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


Tratador = Callable[[Batalha, Mapping[str, Any], Acontecido], None]
_TRATADORES: dict[str, Tratador] = {}


def _evento(tipo: str) -> Callable[[Tratador], Tratador]:
    def registrar(tratador: Tratador) -> Tratador:
        _TRATADORES[tipo] = tratador
        return tratador

    return registrar


def aplicar(batalha: Batalha, tipo: str, dados: Mapping[str, Any]) -> tuple[Batalha, Acontecido]:
    """Devolve outra batalha. Se o evento não vale, a original continua como estava."""
    if batalha.situacao == "encerrado" and tipo not in ("anotar", "ficha"):
        raise EventoInvalido("O combate terminou. Desfaça o encerramento para continuar.")
    nova = deepcopy(batalha)
    acontecido = Acontecido()
    _TRATADORES[tipo](nova, dados, acontecido)
    return nova, acontecido


def refazer(eventos: Iterable[tuple[str, Mapping[str, Any]]]) -> tuple[Batalha, list[Acontecido]]:
    """Aplica todos os eventos, sem copiar o estado a cada um."""
    batalha, historico = Batalha(), []
    for tipo, dados in eventos:
        acontecido = Acontecido()
        _TRATADORES[tipo](batalha, dados, acontecido)
        historico.append(acontecido)
    return batalha, historico


def combatente(dados: Mapping[str, Any]) -> Combatente:
    """Ignora campos de versões futuras e completa os que não existiam."""
    nomes = {campo.name for campo in fields(Combatente)}
    valores = {nome: valor for nome, valor in dados.items() if nome in nomes}
    for nome, tipo in (("efeitos", Efeito), ("contadores", Contador), ("acoes", Acao)):
        valores[nome] = [tipo(**item) for item in valores.get(nome) or []]
    return deepcopy(Combatente(**valores))


# Participantes


@_evento("adicionar")
def _adicionar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    novos = [combatente(item) for item in dados["combatentes"]]
    b.combatentes += novos
    _ordenar(b)
    verbo = "entrou" if len(novos) == 1 else "entraram"
    a.linhas.append(f"{_juntar([item.nome for item in novos])} {verbo} no combate.")


@_evento("remover")
def _remover(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    alvo = b.achar(dados["id"])
    if b.vez == alvo.id:
        outros = [item for item in b.combatentes if item is not alvo and item.ativo]
        if any(item.id in b.ordem for item in outros):
            _avancar(b, a, sem=alvo.id)
        else:
            b.vez = None
    b.combatentes.remove(alvo)
    b.ordem = [id for id in b.ordem if id != alvo.id]
    # Sem o turno que contava o prazo, o efeito fica até alguém tirar.
    for outro in b.combatentes:
        for efeito in outro.efeitos:
            if efeito.de == alvo.id:
                efeito.de = efeito.rodadas = None
    a.linhas.insert(0, f"{alvo.nome} saiu do combate.")


@_evento("editar")
def _editar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    alvo = b.achar(dados["id"])
    campos = dict(dados["campos"])
    if "contadores" in campos:
        campos["contadores"] = [Contador(**item) for item in campos["contadores"]]
    antes = alvo.nome
    for campo, valor in campos.items():
        setattr(alvo, campo, valor)
    alvo.pv_atual = min(alvo.pv_atual, alvo.pv_maximo)
    if "pv_atual" in campos:
        _conferir_queda(alvo, a)
    a.linhas.append(f"{antes}: dados alterados.")


@_evento("ficha")
def _ficha(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    """A ficha do personagem mudou fora do combate. Ela é a referência."""
    alvo = b.achar(dados["id"])
    condicoes = dados["condicoes"]
    for campo, valor in dados["campos"].items():
        if campo == "acoes":
            valor = [Acao(**item) for item in valor]
        setattr(alvo, campo, valor)
    alvo.efeitos = [item for item in alvo.efeitos if not item.chave or item.chave in condicoes]
    atuais = {item.chave for item in alvo.efeitos}
    alvo.efeitos += [
        Efeito(id=f"ficha-{chave}", nome=nome, chave=chave)
        for chave, nome in condicoes.items()
        if chave not in atuais
    ]
    # Só CA, PV máximo e outros números calculados: nada aconteceu no jogo.
    if not dados["so_numeros"]:
        a.linhas.append(f"{alvo.nome}: a ficha mudou fora do combate.")


# Iniciativa e turnos


@_evento("iniciativa")
def _iniciativa(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    for id, valor in dados["valores"].items():
        alvo = b.achar(id)
        alvo.iniciativa = valor
        a.linhas.append(f"{alvo.nome}: Iniciativa {valor}.")
    _ordenar(b)


def _ordenar(b: Batalha) -> None:
    """p. 23: da maior para a menor. Quem empata mantém a ordem que já tinha."""
    posicao = {id: indice for indice, id in enumerate(b.ordem)}
    com_valor = [item for item in b.combatentes if item.iniciativa is not None]
    com_valor.sort(key=lambda item: (-(item.iniciativa or 0), posicao.get(item.id, len(posicao))))
    b.ordem = [item.id for item in com_valor]


@_evento("desempatar")
def _desempatar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    alvo = b.achar(dados["id"])
    if alvo.id not in b.ordem:
        raise EventoInvalido("Este combatente ainda não tem Iniciativa.")
    indice = b.ordem.index(alvo.id)
    outro = indice + (1 if dados["para"] == "depois" else -1)
    if not 0 <= outro < len(b.ordem) or b.achar(b.ordem[outro]).iniciativa != alvo.iniciativa:
        raise EventoInvalido("Só dá para trocar a ordem de quem empatou na Iniciativa (p. 23).")
    b.ordem[indice], b.ordem[outro] = b.ordem[outro], b.ordem[indice]
    a.linhas.append(f"{alvo.nome} age {dados['para']} de {b.achar(b.ordem[indice]).nome}.")


@_evento("comecar")
def _comecar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    if b.situacao != "preparacao":
        raise EventoInvalido("O combate já começou.")
    faltam = [item.nome for item in b.combatentes if item.iniciativa is None]
    if faltam:
        raise EventoInvalido(f"Falta a Iniciativa de {_juntar(faltam)}.")
    if not any(item.ativo for item in b.combatentes):
        raise EventoInvalido("Adicione quem vai lutar.")
    b.situacao = "andamento"
    b.rodada = 1
    a.linhas.append("O combate começou. Rodada 1.")
    primeiro = next(id for id in b.ordem if b.achar(id).ativo)
    _iniciar_turno(b, primeiro, a)


@_evento("passar_turno")
def _passar_turno(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    _exigir_andamento(b)
    if not any(b.achar(id).ativo for id in b.ordem):
        raise EventoInvalido("Não há ninguém de pé para agir.")
    if b.vez:
        _contar_prazos(b, b.vez, "fim", a)
    _avancar(b, a)


def _avancar(b: Batalha, a: Acontecido, sem: str | None = None) -> None:
    indice = b.ordem.index(b.vez) if b.vez in b.ordem else -1
    while True:
        indice += 1
        if indice >= len(b.ordem):
            indice = 0
            b.rodada += 1
            a.linhas.append(f"Rodada {b.rodada}.")
        id = b.ordem[indice]
        if id == sem:
            continue
        if b.achar(id).ativo:
            return _iniciar_turno(b, id, a)
        # O morto não age, mas os prazos contados no turno dele continuam correndo.
        _contar_prazos(b, id, "inicio", a)
        _contar_prazos(b, id, "fim", a)


def _iniciar_turno(b: Batalha, id: str, a: Acontecido) -> None:
    b.vez = id
    alvo = b.achar(id)
    alvo.acao_usada = alvo.acao_bonus_usada = alvo.reacao_usada = False
    for contador in alvo.contadores:
        if contador.volta == "turno":
            contador.gasto = 0
    a.linhas.append(f"Turno de {alvo.nome}.")
    _contar_prazos(b, id, "inicio", a)
    if alvo.pv_atual == 0 and alvo.sucessos_morte < 3:
        a.avisos.append(f"{alvo.nome} está com 0 PV: jogue a Salvaguarda Contra a Morte.")


def _contar_prazos(b: Batalha, id: str, momento: str, a: Acontecido) -> None:
    for alvo in b.combatentes:
        for efeito in list(alvo.efeitos):
            if efeito.de != id or efeito.momento != momento or efeito.rodadas is None:
                continue
            efeito.rodadas -= 1
            if efeito.rodadas <= 0:
                alvo.efeitos.remove(efeito)
                a.linhas.append(f"{alvo.nome}: {efeito.nome} terminou.")


@_evento("gastar")
def _gastar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    alvo = b.achar(dados["id"])
    campo, nome = {
        "acao": ("acao_usada", "ação"),
        "acao_bonus": ("acao_bonus_usada", "Ação Bônus"),
        "reacao": ("reacao_usada", "Reação"),
    }[dados["o_que"]]
    setattr(alvo, campo, dados["usada"])
    a.linhas.append(f"{alvo.nome} {'usou' if dados['usada'] else 'recuperou'} a {nome}.")


@_evento("contador")
def _contador(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    alvo = b.achar(dados["id"])
    contador = next((item for item in alvo.contadores if item.nome == dados["nome"]), None)
    if contador is None:
        raise EventoInvalido("Este combatente não tem essa habilidade.")
    contador.gasto = min(dados["gasto"], contador.total)
    restam = contador.total - contador.gasto
    a.linhas.append(f"{alvo.nome}: {contador.nome}, {restam} de {contador.total} disponíveis.")


# Dano, cura e morte


@_evento("dano")
def _dano(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    tipo = dados.get("tipo_dano")
    for item in dados["alvos"]:
        alvo = b.achar(item["id"])
        dano, motivo = _reduzir(alvo, dados["valor"], tipo, metade=item["metade"])
        antes = alvo.pv_atual
        era_morto = alvo.morto
        _gravar(alvo, jogo.sofrer_dano(_estado(alvo), alvo.pv_maximo, dano,
                                       critico=dados["critico"]))  # fmt: skip
        nome_do_dano = f" {tipo}" if tipo else ""
        a.linhas.append(f"{alvo.nome} sofreu {dano} de dano{nome_do_dano}{motivo}.")
        if antes > 0 or alvo.morto != era_morto:
            _conferir_queda(alvo, a)
        elif not alvo.morto and dano:
            a.linhas.append(f"{alvo.nome}: {alvo.falhas_morte} de 3 falhas contra a morte.")
        if alvo.concentracao and dano:
            # p. 364: 10 ou metade do dano, o que for maior, até 30.
            cd = min(30, max(10, dano // 2))
            a.avisos.append(
                f"{alvo.nome}: salvaguarda de Constituição CD {cd} para manter {alvo.concentracao}."
            )


def _reduzir(alvo: Combatente, valor: int, tipo: str | None, *, metade: bool) -> tuple[int, str]:
    """p. 28: primeiro os ajustes, depois a Resistência e por último a Vulnerabilidade."""
    motivos = []
    if metade:
        valor //= 2
        motivos.append("metade")
    if tipo in alvo.imunidades:
        return 0, " (Imunidade)"
    if tipo in alvo.resistencias:
        valor //= 2
        motivos.append("Resistência")
    if tipo in alvo.vulnerabilidades:
        valor *= 2
        motivos.append("Vulnerabilidade")
    return valor, f" ({', '.join(motivos)})" if motivos else ""


def _estado(alvo: Combatente) -> Estado:
    return Estado(**{campo: getattr(alvo, campo) for campo in CAMPOS_DO_ESTADO})


def _gravar(alvo: Combatente, estado: Estado) -> None:
    for campo in CAMPOS_DO_ESTADO:
        setattr(alvo, campo, getattr(estado, campo))


def _conferir_queda(alvo: Combatente, a: Acontecido) -> None:
    if alvo.pv_atual > 0:
        return
    alvo.concentracao = None
    if not alvo.personagem_id and not alvo.cai_inconsciente:
        alvo.morto = True
    a.linhas.append(f"{alvo.nome} {'morreu' if alvo.morto else 'caiu Inconsciente'}.")


@_evento("cura")
def _cura(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    for id in dados["ids"]:
        alvo = b.achar(id)
        if alvo.morto:
            raise EventoInvalido(f"{alvo.nome} está morto. Traga de volta antes de curar.")
        antes = alvo.pv_atual
        _gravar(alvo, jogo.curar(_estado(alvo), alvo.pv_maximo, dados["valor"]))
        a.linhas.append(f"{alvo.nome} recuperou {alvo.pv_atual - antes} PV.")


@_evento("temporarios")
def _temporarios(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    for id in dados["ids"]:
        alvo = b.achar(id)
        _gravar(alvo, jogo.receber_temporarios(_estado(alvo), dados["valor"]))
        a.linhas.append(f"{alvo.nome} tem {alvo.pv_temporarios} PV Temporários.")


@_evento("salvaguarda_morte")
def _salvaguarda_morte(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    """p. 28-29"""
    alvo = b.achar(dados["id"])
    if alvo.morto or alvo.pv_atual > 0 or alvo.sucessos_morte >= 3:
        raise EventoInvalido(f"{alvo.nome} não precisa de Salvaguarda Contra a Morte.")
    dado = dados["d20"]
    if dado == 20:
        _gravar(alvo, jogo.curar(_estado(alvo), alvo.pv_maximo, 1))
        a.linhas.append(f"{alvo.nome} tirou 20 e voltou com 1 PV.")
        return
    if dado >= 10:
        alvo.sucessos_morte += 1
        texto = f"{alvo.sucessos_morte} de 3 sucessos"
    else:
        alvo.falhas_morte = min(3, alvo.falhas_morte + (2 if dado == 1 else 1))
        texto = f"{alvo.falhas_morte} de 3 falhas"
    a.linhas.append(f"{alvo.nome} tirou {dado} contra a morte: {texto}.")
    if alvo.falhas_morte == 3:
        alvo.morto = True
        a.linhas.append(f"{alvo.nome} morreu.")
    elif alvo.sucessos_morte == 3:
        alvo.falhas_morte = 0
        a.linhas.append(f"{alvo.nome} está estável.")


@_evento("estabilizar")
def _estabilizar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    """p. 29. Três sucessos é como a ficha guarda quem está estável."""
    alvo = b.achar(dados["id"])
    if alvo.morto or alvo.pv_atual > 0:
        raise EventoInvalido(f"{alvo.nome} não está morrendo.")
    alvo.sucessos_morte, alvo.falhas_morte = 3, 0
    a.linhas.append(f"{alvo.nome} está estável.")


@_evento("vida")
def _vida(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    """Morte por decisão do mestre, ou volta de quem morreu."""
    alvo = b.achar(dados["id"])
    alvo.morto = dados["morto"]
    alvo.sucessos_morte = alvo.falhas_morte = 0
    if alvo.morto:
        alvo.pv_atual, alvo.concentracao = 0, None
    else:
        alvo.pv_atual = max(1, alvo.pv_atual)
        alvo.exaustao = min(5, alvo.exaustao)
    a.linhas.append(f"{alvo.nome} {'morreu' if alvo.morto else f'voltou com {alvo.pv_atual} PV'}.")


# Condições e Concentração


@_evento("efeito")
def _efeito(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    modelo = Efeito(**dados["efeito"])
    if modelo.de:
        b.achar(modelo.de)
    for id in dados["ids"]:
        alvo = b.achar(id)
        if modelo.nome in alvo.imunidades:
            a.linhas.append(f"{alvo.nome} é imune a {modelo.nome}.")
            continue
        novo = deepcopy(modelo)
        novo.id = f"{modelo.id}-{id}"
        # p. 29: a mesma condição não se acumula. Fica a que foi aplicada por último.
        alvo.efeitos = [item for item in alvo.efeitos if item.nome != novo.nome]
        alvo.efeitos.append(novo)
        a.linhas.append(f"{alvo.nome}: {novo.nome}{_prazo(b, novo)}.")
        if novo.chave in INCAPACITANTES and alvo.concentracao:
            a.linhas.append(f"{alvo.nome} perdeu a Concentração em {alvo.concentracao}.")
            alvo.concentracao = None


def _prazo(b: Batalha, efeito: Efeito) -> str:
    if efeito.rodadas is None or efeito.de is None:
        return ""
    vezes = "" if efeito.rodadas == 1 else f", {efeito.rodadas} vezes"
    momento = "início" if efeito.momento == "inicio" else "fim"
    return f", até o {momento} do turno de {b.achar(efeito.de).nome}{vezes}"


@_evento("tirar_efeito")
def _tirar_efeito(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    alvo = b.achar(dados["id"])
    efeito = next((item for item in alvo.efeitos if item.id == dados["efeito_id"]), None)
    if efeito is None:
        raise EventoInvalido("Este efeito já terminou.")
    alvo.efeitos.remove(efeito)
    a.linhas.append(f"{alvo.nome}: {efeito.nome} terminou.")


@_evento("exaustao")
def _exaustao(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    """p. 368: o nível 6 mata."""
    alvo = b.achar(dados["id"])
    alvo.exaustao = dados["nivel"]
    a.linhas.append(f"{alvo.nome}: Exaustão {alvo.exaustao}.")
    if alvo.exaustao == 6 and not alvo.morto:
        alvo.morto, alvo.concentracao = True, None
        a.linhas.append(f"{alvo.nome} morreu.")


@_evento("concentracao")
def _concentracao(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    alvo = b.achar(dados["id"])
    antes, alvo.concentracao = alvo.concentracao, dados["em"]
    if antes:
        a.linhas.append(f"{alvo.nome} encerrou a Concentração em {antes}.")
    if alvo.concentracao:
        a.linhas.append(f"{alvo.nome} se concentra em {alvo.concentracao}.")


# Registro e fim


@_evento("anotar")
def _anotar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    a.linhas.append(dados["texto"])


@_evento("encerrar")
def _encerrar(b: Batalha, dados: Mapping[str, Any], a: Acontecido) -> None:
    _exigir_andamento(b)
    b.situacao, b.vez = "encerrado", None
    a.linhas.append(f"O combate terminou na rodada {b.rodada}.")
    if xp := sum(item.xp for item in b.combatentes if item.lado == "inimigos" and item.morto):
        a.linhas.append(f"XP das criaturas mortas: {xp}.")


def _exigir_andamento(b: Batalha) -> None:
    if b.situacao != "andamento":
        raise EventoInvalido("O combate ainda não começou.")


def _juntar(nomes: list[str]) -> str:
    return nomes[0] if len(nomes) == 1 else f"{', '.join(nomes[:-1])} e {nomes[-1]}"

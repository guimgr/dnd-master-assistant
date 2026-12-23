"""Perseguições. Livro do Mestre, p. 89 a 91.

O texto das complicações fica no livro; aqui estão só os números, conferidos em
tests/test_motor_com_livro.py.
"""

from dataclasses import dataclass, field

from app.rules_engine.base import Ref
from app.rules_engine.sorteio import Dado, jogar

REF_CORRER = Ref("dmg", 89)
REF_FUGA = Ref("dmg", 90)
REF_COMPLICACOES = Ref("dmg", 91)
CORRIDAS_LIVRES = 3
CD_CORRER = 10
EXAUSTAO_MAXIMA = 5
PRESA, PERSEGUIDOR = "presa", "perseguidor"


class AcaoInvalida(ValueError):
    """Mensagem pronta para a pessoa."""


@dataclass(frozen=True)
class Complicacao:
    nome: str
    # Sem CD quando não há salvaguarda.
    cd: int = 0
    atributos: tuple[str, ...] = ()
    # Metros que a falha tira do movimento. Terreno difícil custa um a mais por metro.
    custo: float = 0
    dano: str = ""
    tipo_dano: str = ""
    caido: bool = False
    # Cego: metade do deslocamento neste turno.
    cego: bool = False
    # Metros que evitam a salvaguarda, se a pessoa preferir gastá-los.
    evitar: float = 0
    # O que o mestre resolve à mão.
    lembrete: str = ""


COMPLICACOES = {
    "urbana": {
        1: Complicacao("Obstáculo grande", 10, ("Destreza",), 3),
        2: Complicacao("Multidão", 10, ("Força", "Destreza", "Carisma"), 3),
        3: Complicacao("Labirinto de caixotes", 10, ("Destreza", "Inteligência"), 3),
        4: Complicacao("Chão escorregadio", 10, ("Destreza",), caido=True),
        5: Complicacao(
            "Briga no caminho", 15, ("Força", "Destreza", "Carisma"), 3, "2d4", "contundente"
        ),
        6: Complicacao("Curva acentuada", 10, ("Destreza",), 0, "1d4", "contundente"),
    },
    "natureza": {
        1: Complicacao(
            "Enxame de insetos", lembrete="O enxame usa uma ação dele contra quem passa."
        ),
        2: Complicacao("Córrego ou barranco", 10, ("Força", "Destreza"), 3),
        3: Complicacao("Areia, cinzas, neve ou pólen", 10, ("Constituição",), cego=True),
        # Uma queda de 3 metros: Livro do Jogador, p. 374.
        4: Complicacao("Queda repentina", 10, ("Destreza",), 0, "1d6", "contundente", caido=True),
        5: Complicacao("Vinha-lâmina", 15, ("Destreza",), 0, "1d10", "cortante", evitar=3),
        6: Complicacao(
            "Criatura nativa", 10, ("Sabedoria", "Carisma"),
            lembrete="Se falhar, a criatura entra na perseguição, atrás de quem falhou.",
        ),
    },
}  # fmt: skip
LADOS_DA_COMPLICACAO = 12


@dataclass
class Corredor:
    id: str
    nome: str
    lado: str
    iniciativa: int
    # Metros por turno, já com a Exaustão que a criatura tinha ao começar.
    deslocamento: float = 9
    # Metros desde o ponto em que a perseguição começou.
    posicao: float = 0
    salvaguardas: dict[str, int] = field(default_factory=dict)
    furtividade: int = 0
    percepcao_passiva: int = 10
    constituicao: int = 0
    personagem_id: str | None = None
    exaustao_inicial: int = 0
    # Níveis ganhos na perseguição. Saem com qualquer descanso (p. 89).
    exaustao: int = 0
    corridas: int = 0
    agiu: bool = False
    # "ativo", "escapou", "desistiu", "alcancada" ou "fora"
    situacao: str = "ativo"
    complicacao: int | None = None

    @property
    def corridas_livres(self) -> int:
        return max(1, CORRIDAS_LIVRES + self.constituicao)

    @property
    def penalidade(self) -> int:
        """Livro do Jogador, p. 368: 2 a menos por nível em todo Teste de D20."""
        return 2 * (self.exaustao_inicial + self.exaustao)

    @property
    def metros(self) -> float:
        return max(0, self.deslocamento - 1.5 * self.exaustao)


@dataclass
class Perseguicao:
    ambiente: str = "urbana"
    corredores: list[Corredor] = field(default_factory=list)
    rodada: int = 1
    # "turnos", "fuga" (fim da rodada) ou "encerrada"
    fase: str = "turnos"
    registro: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Turno:
    corridas: int = 1
    # Como lidar com a complicação: atributo escolhido, "metros" para gastar movimento.
    resposta: str | None = None
    # Resultado de quem jogou na mesa. Vazio, o aplicativo joga.
    total: int | None = None
    # Metros percorridos, quando a mesa decide outro valor.
    metros: float | None = None


@dataclass(frozen=True)
class Fuga:
    corredor_id: str
    # Nunca saiu do campo de visão do líder: falha automática.
    a_vista: bool = False
    # 1, 0 ou -1
    vantagem: int = 0
    total: int | None = None


def ordem(p: Perseguicao) -> list[Corredor]:
    return sorted(p.corredores, key=lambda item: -item.iniciativa)


def ativos(p: Perseguicao, lado: str | None = None) -> list[Corredor]:
    return [c for c in ordem(p) if c.situacao == "ativo" and lado in (None, c.lado)]


def da_vez(p: Perseguicao) -> Corredor | None:
    if p.fase != "turnos":
        return None
    return next((item for item in ativos(p) if not item.agiu), None)


def lider(p: Perseguicao) -> Corredor | None:
    """p. 89: o perseguidor mais próximo de uma presa."""
    presas = ativos(p, PRESA)
    if not presas:
        return None
    return min(
        ativos(p, PERSEGUIDOR),
        key=lambda c: min(abs(presa.posicao - c.posicao) for presa in presas),
        default=None,
    )


def mais_proximo(p: Perseguicao, corredor: Corredor) -> tuple[Corredor, float] | None:
    """O adversário mais próximo e a distância até ele."""
    outros = ativos(p, PERSEGUIDOR if corredor.lado == PRESA else PRESA)
    pares = [(item, abs(item.posicao - corredor.posicao)) for item in outros]
    return min(pares, key=lambda par: par[1], default=None)


def _d20(dado: Dado, vantagem: int = 0) -> tuple[int, str]:
    dados = [dado(20) for _ in range(2 if vantagem else 1)]
    return (max if vantagem > 0 else min)(dados), " e ".join(map(str, dados))


def jogar_turno(p: Perseguicao, turno: Turno, dado: Dado) -> list[str]:
    corredor = da_vez(p)
    if corredor is None:
        raise AcaoInvalida("Não há turno em aberto.")
    linhas: list[str] = []
    metros, custo = corredor.metros, 0.0
    if corredor.complicacao:
        metros, custo = _complicacao(p, corredor, turno, dado, linhas)
    livre = max(0, metros * (1 + turno.corridas) - custo)
    if turno.metros is not None:
        percorrido = turno.metros
    else:
        percorrido = _sem_passar(p, corredor, livre)
    corredor.posicao = round(corredor.posicao + percorrido, 1)
    vezes = "uma ação" if turno.corridas == 1 else f"{turno.corridas} ações"
    acao = f", com {vezes} Correr" if turno.corridas else ", sem Correr"
    linhas.append(f"{corredor.nome} avança {_numero(percorrido)} m{acao}.")
    _cansaco(corredor, turno.corridas, dado, linhas)
    corredor.agiu, corredor.complicacao = True, None
    _nova_complicacao(p, corredor, dado, linhas)
    _seguir(p, linhas)
    return _registrar(p, linhas)


def _sem_passar(p: Perseguicao, corredor: Corredor, metros: float) -> float:
    """O perseguidor para ao lado da presa mais próxima à frente dele."""
    if corredor.lado == PRESA:
        return metros
    frente = [c.posicao for c in ativos(p, PRESA) if c.posicao >= corredor.posicao]
    return min(metros, min(frente) - corredor.posicao) if frente else metros


def _complicacao(
    p: Perseguicao, corredor: Corredor, turno: Turno, dado: Dado, linhas: list[str]
) -> tuple[float, float]:
    """Metros de deslocamento e metros perdidos depois de resolver a complicação."""
    item = COMPLICACOES[p.ambiente][corredor.complicacao]
    metros = corredor.metros
    if not item.cd:
        linhas.append(f"{corredor.nome}: {item.nome.lower()}. {item.lembrete}")
        return metros, 0
    if turno.resposta == "metros" and item.evitar:
        linhas.append(f"{corredor.nome} gasta {_numero(item.evitar)} m e evita: {item.nome}.")
        return metros, item.evitar
    if turno.resposta not in item.atributos:
        raise AcaoInvalida(f"Escolha como {corredor.nome} enfrenta: {item.nome.lower()}.")
    total, detalhe = turno.total, "jogado na mesa"
    if total is None:
        natural, detalhe = _d20(dado)
        total = natural + corredor.salvaguardas.get(turno.resposta, 0) - corredor.penalidade
        detalhe = f"d20: {detalhe}"
    texto = f"{corredor.nome}, {item.nome.lower()}: {turno.resposta} {total} ({detalhe})"
    if total >= item.cd:
        linhas.append(f"{texto}, passa pela CD {item.cd}.")
        return metros, 0
    linhas.append(f"{texto}, falha na CD {item.cd}.")
    if item.dano:
        dano = jogar(item.dano, dado)
        linhas.append(f"{corredor.nome} sofre {dano.total} de dano {item.tipo_dano} ({item.dano}).")
    if item.lembrete:
        linhas.append(item.lembrete)
    if item.cego:
        linhas.append(f"{corredor.nome} fica Cego até o fim do turno: metade do deslocamento.")
        return metros / 2, item.custo
    if item.caido:
        # Livro do Jogador, p. 364: levantar custa metade do deslocamento.
        linhas.append(f"{corredor.nome} cai e gasta metade do deslocamento para se levantar.")
        return metros, item.custo + metros // 2
    return metros, item.custo


def _cansaco(corredor: Corredor, corridas: int, dado: Dado, linhas: list[str]) -> None:
    for _ in range(corridas):
        corredor.corridas += 1
        if corredor.corridas <= corredor.corridas_livres:
            continue
        natural, _texto = _d20(dado)
        total = natural + corredor.salvaguardas.get("Constituição", 0) - corredor.penalidade
        if total >= CD_CORRER:
            linhas.append(f"{corredor.nome} aguenta correr mais: Constituição {total}.")
            continue
        corredor.exaustao += 1
        nivel = corredor.exaustao_inicial + corredor.exaustao
        linhas.append(f"{corredor.nome} se cansa: Constituição {total}, Exaustão {nivel}.")
        if nivel >= EXAUSTAO_MAXIMA:
            corredor.situacao = "desistiu"
            linhas.append(f"{corredor.nome} desiste da perseguição.")
            return


def _nova_complicacao(
    p: Perseguicao, corredor: Corredor, dado: Dado, linhas: list[str]
) -> None:
    """p. 90: um d12 no fim do turno. Afeta o próximo na ordem, e não quem jogou."""
    valor = dado(LADOS_DA_COMPLICACAO)
    item = COMPLICACOES[p.ambiente].get(valor)
    if item is None:
        return
    fila = ordem(p)
    indice = fila.index(corredor)
    proximo = next(
        (c for c in fila[indice + 1 :] + fila[:indice] if c.situacao == "ativo"), None
    )
    if proximo:
        proximo.complicacao = valor
        linhas.append(f"Complicação para {proximo.nome} (d12: {valor}): {item.nome.lower()}.")


def tentar_fuga(p: Perseguicao, fugas: list[Fuga], dado: Dado) -> list[str]:
    """p. 90: na contagem 0 de Iniciativa, contra a maior Percepção Passiva."""
    if p.fase != "fuga":
        raise AcaoInvalida("A fuga só é testada no fim da rodada.")
    if not ativos(p, PERSEGUIDOR):
        raise AcaoInvalida("Não há mais ninguém perseguindo.")
    alvo = max(c.percepcao_passiva for c in ativos(p, PERSEGUIDOR))
    pedidos = {item.corredor_id: item for item in fugas}
    linhas = []
    for presa in ativos(p, PRESA):
        pedido = pedidos.get(presa.id, Fuga(presa.id))
        if pedido.a_vista:
            linhas.append(f"{presa.nome} não saiu da vista do líder e não escapa.")
            continue
        total, detalhe = pedido.total, "jogado na mesa"
        if total is None:
            natural, detalhe = _d20(dado, pedido.vantagem)
            total = natural + presa.furtividade - presa.penalidade
            detalhe = f"d20: {detalhe}"
        texto = f"{presa.nome}, Furtividade {total} ({detalhe}) contra Percepção Passiva {alvo}"
        if total > alvo:
            presa.situacao = "escapou"
            linhas.append(f"{texto}: escapa.")
        else:
            linhas.append(f"{texto}: a perseguição continua.")
    p.rodada += 1
    p.fase = "turnos"
    for corredor in p.corredores:
        corredor.agiu = False
    _seguir(p, linhas)
    return _registrar(p, linhas)


def mudar_situacao(p: Perseguicao, corredor: Corredor, situacao: str) -> list[str]:
    if p.fase == "encerrada":
        raise AcaoInvalida("A perseguição já terminou.")
    textos = {
        "ativo": "volta à perseguição",
        "alcancada": "não consegue mais fugir",
        "desistiu": "desiste da perseguição",
        "escapou": "escapa",
        "fora": "sai da perseguição",
    }
    corredor.situacao = situacao
    linhas = [f"{corredor.nome} {textos[situacao]}."]
    _seguir(p, linhas)
    return _registrar(p, linhas)


def retirar(p: Perseguicao, corredor: Corredor) -> None:
    """Tira quem entrou por engano. Sem os dois lados, espera alguém entrar."""
    p.corredores.remove(corredor)
    if ativos(p, PRESA) and ativos(p, PERSEGUIDOR):
        _seguir(p, [])


def _seguir(p: Perseguicao, linhas: list[str]) -> None:
    if not ativos(p, PRESA) or not ativos(p, PERSEGUIDOR):
        p.fase = "encerrada"
        quem = "presas" if not ativos(p, PRESA) else "perseguidores"
        linhas.append(f"Fim da perseguição: não restam {quem}.")
    elif p.fase == "turnos" and da_vez(p) is None:
        p.fase = "fuga"


def _registrar(p: Perseguicao, linhas: list[str]) -> list[str]:
    p.registro += linhas
    return linhas


def _numero(valor: float) -> str:
    return f"{round(valor, 1):g}".replace(".", ",")

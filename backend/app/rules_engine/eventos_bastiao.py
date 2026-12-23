"""Turno e eventos de bastião. Livro do Mestre, p. 333, 336 e 350 a 352."""

from dataclasses import dataclass, field

from app.rules_engine import dinheiro
from app.rules_engine.bastiao import Defensor, mover_obras
from app.rules_engine.ordens import PO, Contexto, OrdemInvalida, trabalhar
from app.rules_engine.sorteio import jogar
from app.rules_engine.tesouro import TEMAS

# p. 350: maior resultado do d100.
EVENTOS = (
    (50, "Tudo está bem"), (55, "Ataque"), (58, "Contratado criminoso"),
    (63, "Contratados perdidos"), (72, "Descoberta mágica"), (76, "Hóspede"),
    (79, "Oportunidade extraordinária"), (83, "Pedido de ajuda"), (91, "Refugiados"),
    (98, "Tesouro"), (100, "Visitantes amigáveis"),
)  # fmt: skip
# p. 352: maior resultado do d100 e tabela do cap. 7. Os itens mágicos pedem um tema.
TESOUROS = (
    (40, "Objetos de Arte de 25 PO"), (63, "Objetos de Arte de 250 PO"),
    (73, "Objetos de Arte de 750 PO"), (75, "Objetos de Arte de 2.500 PO"),
    (90, "Comuns"), (98, "Incomuns"), (100, "Raros"),
)  # fmt: skip
DADOS_DO_ATAQUE = 6
CUSTO_DA_OPORTUNIDADE = 500 * PO
SIM, NAO = "sim", "nao"


@dataclass
class Evento:
    nome: str
    # Resultado do d100. Zero enquanto a pessoa escolhe entre duas jogadas.
    valor: int
    textos: list[str] = field(default_factory=list)
    # O que falta decidir: jogada, suborno, oportunidade, ajuda, descoberta ou tema.
    decisao: str | None = None
    # Respostas aceitas, quando são poucas.
    opcoes: list[str] = field(default_factory=list)
    # Preço de aceitar.
    custo_pc: int = 0
    instalacao_id: str | None = None
    # d100 do tesouro, enquanto falta escolher o tema.
    tesouro: int = 0


def nome_do_evento(valor: int) -> str:
    return next(nome for ate, nome in EVENTOS if valor <= ate)


def passar_dias(
    contexto: Contexto, turno: int, dias: int, *, zelar: bool, trabalhos_continuam: bool
) -> list[tuple[str, list[str]]]:
    """Move obras e ordens. Devolve o que aconteceu em cada instalação."""
    bastiao = contexto.bastiao
    resultados = [("", mover_obras(bastiao, dias, contexto.novo_id))]
    if bastiao.conjurador_dias:
        bastiao.conjurador_dias = max(0, bastiao.conjurador_dias - dias)
        if not bastiao.conjurador_dias:
            resultados[0][1].append("O conjurador convidado foi embora.")
    # p. 336: com a ordem zelar, todos os contratados cuidam da manutenção.
    if not zelar or trabalhos_continuam:
        for item in bastiao.especiais():
            if item.fora_ate >= turno:
                continue
            contexto.textos = []
            trabalhar(contexto, item, dias)
            resultados.append((item.nome, contexto.textos))
    contexto.textos = []
    return [(nome, textos) for nome, textos in resultados if textos]


def sortear_evento(contexto: Contexto, turno: int, valor: int | None = None) -> Evento:
    """Uma jogada por turno em que o bastião está sob a ordem zelar (p. 350)."""
    if contexto.bastiao.paz_interior and valor is None:
        # p. 340: jogar duas vezes e escolher um dos resultados.
        contexto.bastiao.paz_interior = False
        jogadas = sorted({contexto.dado(100), contexto.dado(100)})
        if len(jogadas) > 1:
            return Evento("Paz interior", 0, decisao="jogada", opcoes=[str(v) for v in jogadas])
        valor = jogadas[0]
    valor = contexto.dado(100) if valor is None else valor
    return _acontecer(contexto, turno, Evento(nome_do_evento(valor), valor))


def resolver(
    contexto: Contexto, turno: int, evento: Evento, resposta: str
) -> tuple[int, Evento | None]:
    """Aplica a decisão. Devolve o que foi pago e, se houver, o evento que veio em seguida."""
    if evento.decisao is None:
        raise OrdemInvalida("Este evento já foi resolvido.")
    if evento.opcoes and resposta not in evento.opcoes:
        raise OrdemInvalida("Escolha uma das opções do evento.")
    decisao, evento.decisao = evento.decisao, None
    evento.opcoes = []
    contexto.textos = evento.textos
    if decisao == "jogada":
        evento.textos.append(f"Escolheu o resultado {resposta}.")
        return 0, sortear_evento(contexto, turno, int(resposta))
    if decisao == "suborno":
        return _suborno(contexto, turno, evento, resposta), None
    if decisao == "oportunidade":
        if resposta == NAO:
            contexto.anotar("Recusou a oportunidade. Nada mais acontece.")
            return 0, None
        contexto.anotar("Aproveitou a oportunidade por 500 PO.")
        while nome_do_evento(valor := contexto.dado(100)) == evento.nome:
            pass
        return evento.custo_pc, sortear_evento(contexto, turno, valor)
    if decisao == "ajuda":
        _ajudar(contexto, resposta)
    elif decisao == "descoberta":
        if not resposta.strip():
            raise OrdemInvalida("Diga qual é a poção ou o pergaminho.")
        registro = contexto.catalogo.por_nome("item_magico", resposta)
        contexto.guardar(resposta.strip(), chave=registro.chave if registro else None)
    else:
        raridade = next(nome for ate, nome in TESOUROS if evento.tesouro <= ate)
        nome, chave = contexto.sortear(f"{resposta} — {raridade}")
        contexto.guardar(nome, chave=chave)
    return 0, None


def _acontecer(contexto: Contexto, turno: int, evento: Evento) -> Evento:
    contexto.textos = evento.textos
    acontecer = {
        "Tudo está bem": _tudo_bem, "Ataque": _ataque, "Contratado criminoso": _criminoso,
        "Contratados perdidos": _perdidos, "Descoberta mágica": _descoberta, "Hóspede": _hospede,
        "Oportunidade extraordinária": _oportunidade, "Pedido de ajuda": _pedido,
        "Refugiados": _refugiados, "Tesouro": _tesouro, "Visitantes amigáveis": _visitantes,
    }[evento.nome]  # fmt: skip
    acontecer(contexto, turno, evento)
    return evento


def _tudo_bem(contexto: Contexto, turno: int, evento: Evento) -> None:
    contexto.anotar(contexto.sortear("Tudo Está Bem")[0])


def _ataque(contexto: Contexto, turno: int, evento: Evento) -> None:
    bastiao = contexto.bastiao
    if bastiao.conjurador_dias:
        bastiao.conjurador_dias = 0
        contexto.anotar("O conjurador convidado partiu com o ataque.")
    if bastiao.refugiados:
        bastiao.refugiados = 0
        contexto.anotar("Os refugiados foram embora com o ataque.")
    if bastiao.monstro_amigo:
        bastiao.monstro_amigo = False
        contexto.anotar("O hóspede monstruoso defendeu o bastião e partiu. Ninguém morreu.")
        return
    defesa = bastiao.defesa()
    if not defesa:
        _tirar_de_uso(contexto, turno, evento, "foi danificada, porque não havia defensores")
        return
    # p. 334: muralha completa. p. 344: tenentes alojados.
    quantos = DADOS_DO_ATAQUE - 2 * bastiao.muralha_completa
    quantos = max(0, quantos - bastiao.tenentes * bastiao.tenentes_alojados)
    abastecidos = [item for item in bastiao.instalacoes if item.abastecido]
    lados = 8 if abastecidos else 6
    dados = [contexto.dado(lados) for _ in range(quantos)]
    mortes = min(dados.count(1), len(defesa))
    jogada = f"{quantos}d{lados}: {', '.join(map(str, dados))}" if dados else "nenhum dado"
    contexto.anotar(f"O ataque foi derrotado ({jogada}). Defensores mortos: {mortes}.")
    for _ in range(mortes):
        _perder_defensor(contexto)
    for item in abastecidos:
        item.abastecido = False
        contexto.anotar("O equipamento do arsenal foi gasto.")


def _perder_defensor(contexto: Contexto) -> None:
    """O livro não diz quem morre. Interpretação: um deles, ao acaso."""
    defesa = contexto.bastiao.defesa()
    morto = defesa[contexto.dado(len(defesa)) - 1]
    contexto.bastiao.defensores.remove(morto)
    contexto.anotar(f"{morto.nome} morreu.")


def _alguma_especial(contexto: Contexto):
    especiais = contexto.bastiao.especiais()
    return especiais[contexto.dado(len(especiais)) - 1] if especiais else None


def _tirar_de_uso(contexto: Contexto, turno: int, evento: Evento, motivo: str) -> None:
    item = _alguma_especial(contexto)
    if item is None:
        contexto.anotar("Não há instalação especial para ser afetada.")
        return
    item.fora_ate = turno + 1
    evento.instalacao_id = item.id
    contexto.anotar(f"{item.nome} {motivo}. Fica fora de uso no próximo turno.")


def _perdidos(contexto: Contexto, turno: int, evento: Evento) -> None:
    _tirar_de_uso(contexto, turno, evento, "perdeu os contratados")


def _criminoso(contexto: Contexto, turno: int, evento: Evento) -> None:
    item = _alguma_especial(contexto)
    if item is None:
        contexto.anotar("Não há contratados.")
        return
    evento.instalacao_id = item.id
    evento.custo_pc = jogar("1d6 × 100", contexto.dado).total * PO
    evento.decisao, evento.opcoes = "suborno", [SIM, NAO]
    contexto.anotar(
        f"Um contratado de {item.nome} é procurado. O suborno custa "
        f"{dinheiro.escrever(evento.custo_pc)}."
    )


def _suborno(contexto: Contexto, turno: int, evento: Evento, resposta: str) -> int:
    if resposta == SIM:
        contexto.anotar("Suborno pago. O contratado ficou.")
        return evento.custo_pc
    contexto.anotar("O contratado foi preso e será substituído sem custo.")
    item = contexto.bastiao.achar(evento.instalacao_id or "")
    if item is not None and item.contratados <= 1:
        item.fora_ate = turno + 1
        contexto.anotar(f"{item.nome} ficou sem contratados e não funciona no próximo turno.")
    return 0


def _descoberta(contexto: Contexto, turno: int, evento: Evento) -> None:
    evento.decisao = "descoberta"
    contexto.anotar("Os contratados descobriram uma poção ou um pergaminho incomum, à sua escolha.")


def _hospede(contexto: Contexto, turno: int, evento: Evento) -> None:
    valor = contexto.dado(4)
    if valor == 1:
        contexto.anotar("Alguém de grande renome se hospeda por 7 dias.")
        contexto.guardar("Carta de recomendação", notas="Entregue no fim da estadia de 7 dias.")
    elif valor == 2:
        contexto.anotar("O hóspede pede santuário e parte em 7 dias.")
        _presente(contexto, "Presente")
    elif valor == 3:
        contexto.bastiao.defensores.append(Defensor(contexto.novo_id(), "Mercenário hóspede"))
        contexto.anotar("O hóspede é um mercenário: mais um defensor, sem ocupar alojamento.")
    else:
        contexto.bastiao.monstro_amigo = True
        contexto.anotar("O hóspede é um monstro amigável, que defende o bastião uma vez.")


def _presente(contexto: Contexto, nome: str) -> None:
    valor = jogar("1d6 × 100", contexto.dado).total
    contexto.receber(valor * PO)
    contexto.anotar(f"{nome}: {valor} PO.")


def _oportunidade(contexto: Contexto, turno: int, evento: Evento) -> None:
    evento.decisao, evento.opcoes = "oportunidade", [SIM, NAO]
    evento.custo_pc = CUSTO_DA_OPORTUNIDADE
    contexto.anotar("Aproveitar custa 500 PO e traz outro evento.")


def _pedido(contexto: Contexto, turno: int, evento: Evento) -> None:
    if not contexto.bastiao.defesa():
        contexto.anotar("Um líder local pediu ajuda, mas não há defensores para enviar.")
        return
    evento.decisao = "ajuda"
    contexto.anotar("Um líder local pede ajuda. Diga quantos defensores vão.")


def _ajudar(contexto: Contexto, resposta: str) -> None:
    quantos, ha = int(resposta) if resposta.isdecimal() else -1, len(contexto.bastiao.defesa())
    if not 0 <= quantos <= ha:
        raise OrdemInvalida(f"Envie de 0 a {ha} defensores.")
    if not quantos:
        contexto.anotar("Nenhuma ajuda foi enviada.")
        return
    jogada = jogar(f"{quantos}d6", contexto.dado)
    recompensa = jogar("1d6 × 100", contexto.dado).total
    conseguiu = jogada.total >= 10
    if not conseguiu:
        recompensa //= 2
    contexto.receber(recompensa * PO)
    contexto.anotar(
        f"{quantos} foram ajudar ({quantos}d6 = {jogada.total}). O problema foi resolvido. "
        f"Recompensa: {recompensa} PO."
    )
    if not conseguiu:
        _perder_defensor(contexto)


def _refugiados(contexto: Contexto, turno: int, evento: Evento) -> None:
    quantos = jogar("2d4", contexto.dado).total
    contexto.bastiao.refugiados += quantos
    contexto.anotar(f"{quantos} refugiados chegaram e ficam até acharem um lar ou haver um ataque.")
    _presente(contexto, "Pagamento")


def _tesouro(contexto: Contexto, turno: int, evento: Evento) -> None:
    valor = contexto.dado(100)
    tabela = next(nome for ate, nome in TESOUROS if valor <= ate)
    contexto.anotar(f"Tesouro (d100: {valor}).")
    if tabela.startswith("Objetos"):
        contexto.guardar(contexto.sortear(tabela)[0], notas=tabela)
        return
    evento.decisao, evento.opcoes = "tema", list(TEMAS)
    evento.tesouro = valor
    contexto.anotar(f"Item mágico da tabela {tabela}. Escolha o tema.")


def _visitantes(contexto: Contexto, turno: int, evento: Evento) -> None:
    contexto.anotar("Visitantes pedem para usar uma instalação, sem atrapalhar as ordens.")
    _presente(contexto, "Oferta")


"""Pontos de Vida e descansos durante o jogo. Livro do Jogador, p. 28-29 e 365-366."""

from dataclasses import replace

from app.rules_engine.tipos import Calculo, Estado


class DescansoInvalido(ValueError):
    pass


def pv_atual(estado: Estado, maximo: int) -> int:
    return maximo if estado.pv_atual is None else min(estado.pv_atual, maximo)


def sofrer_dano(estado: Estado, maximo: int, dano: int, *, critico: bool = False) -> Estado:
    """p. 28-29. PV Temporários saem primeiro. Dano maciço mata."""
    absorvido = min(estado.pv_temporarios, dano)
    temporarios = estado.pv_temporarios - absorvido
    restante = dano - absorvido
    atual = pv_atual(estado, maximo)
    estado = replace(estado, pv_temporarios=temporarios)
    if restante == 0:
        return estado
    if atual > 0:
        novo = max(0, atual - restante)
        excedente = restante - atual
        morreu = novo == 0 and excedente >= maximo
        # Zerar os PV deixa a pessoa Inconsciente, o que encerra a Concentração (p. 364).
        concentracao = estado.concentracao if novo else None
        return replace(
            estado, pv_atual=novo, morto=estado.morto or morreu, concentracao=concentracao,
            sucessos_morte=0, falhas_morte=0,
        )  # fmt: skip
    # O livro em português manda dobrar o dano do Acerto Crítico, e não contar duas falhas (p. 28).
    falhas = min(3, estado.falhas_morte + 1)
    morreu = falhas == 3 or restante * (2 if critico else 1) >= maximo
    return replace(estado, falhas_morte=falhas, sucessos_morte=0 if estado.sucessos_morte == 3
                   else estado.sucessos_morte, morto=estado.morto or morreu)  # fmt: skip


def curar(estado: Estado, maximo: int, cura: int) -> Estado:
    """p. 28. Recuperar qualquer PV zera as salvaguardas contra a morte."""
    if estado.morto or cura <= 0:
        return estado
    novo = min(maximo, pv_atual(estado, maximo) + cura)
    return replace(estado, pv_atual=novo, sucessos_morte=0, falhas_morte=0)


def receber_temporarios(estado: Estado, valor: int) -> Estado:
    """p. 29. Não acumulam: fica o maior."""
    return replace(estado, pv_temporarios=max(estado.pv_temporarios, valor))


def descanso_curto(estado: Estado, calculo: Calculo, dados: list[int]) -> Estado:
    """p. 365. `dados` são os resultados dos Dados de Vida que a pessoa jogou."""
    maximo = int(calculo.pontos_vida.valor)
    _pode_descansar(estado, maximo)
    if len(dados) > calculo.nivel - estado.dados_vida_gastos:
        raise DescansoInvalido("Não há tantos Dados de Vida disponíveis.")
    if any(not 1 <= dado <= (calculo.dado_vida or 0) for dado in dados):
        raise DescansoInvalido(f"Cada resultado vai de 1 a {calculo.dado_vida}.")
    constituicao = next(i.modificador for i in calculo.atributos if i.nome == "Constituição")
    cura = sum(max(1, dado + constituicao) for dado in dados)
    gastos = {
        item.nome: novo
        for item in calculo.recursos
        if (novo := _apos_curto(estado.recursos_gastos.get(item.nome, 0), item.recarga))
    }
    return replace(
        curar(estado, maximo, cura),
        dados_vida_gastos=estado.dados_vida_gastos + len(dados),
        recursos_gastos=gastos,
        pacto_gastos=0,
    )


def _apos_curto(gasto: int, recarga: str) -> int:
    if recarga == "curto":
        return 0
    return max(0, gasto - 1) if recarga == "curto_um" else gasto


def descanso_longo(estado: Estado, calculo: Calculo) -> Estado:
    """p. 366"""
    _pode_descansar(estado, int(calculo.pontos_vida.valor))
    return replace(
        estado,
        pv_atual=None,
        pv_temporarios=0,
        dados_vida_gastos=0,
        espacos_gastos={},
        pacto_gastos=0,
        recursos_gastos={},
        sucessos_morte=0,
        falhas_morte=0,
        exaustao=max(0, estado.exaustao - 1),
        concentracao=None,
        inspiracao=estado.inspiracao or calculo.inspiracao_no_descanso,
    )


def _pode_descansar(estado: Estado, maximo: int) -> None:
    if estado.morto or pv_atual(estado, maximo) < 1:
        raise DescansoInvalido("É preciso ter pelo menos 1 Ponto de Vida para descansar.")


def ajustar(estado: Estado, calculo: Calculo) -> Estado:
    """O estado dentro dos limites da ficha atual, que podem ter mudado desde que foi gravado."""
    totais = {str(item.circulo): item.total for item in calculo.espacos}
    maximos = {item.nome: item.maximo for item in calculo.recursos}
    return replace(
        estado,
        pv_atual=pv_atual(estado, int(calculo.pontos_vida.valor)),
        dados_vida_gastos=min(estado.dados_vida_gastos, calculo.nivel),
        espacos_gastos=_limitar(estado.espacos_gastos, totais),
        pacto_gastos=min(estado.pacto_gastos, calculo.pacto.total if calculo.pacto else 0),
        recursos_gastos=_limitar(estado.recursos_gastos, maximos),
    )


def _limitar(gastos: dict[str, int], limites: dict[str, int]) -> dict[str, int]:
    return {nome: min(gasto, limites[nome]) for nome, gasto in gastos.items() if nome in limites}

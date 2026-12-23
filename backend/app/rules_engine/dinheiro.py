"""Moedas. Livro do Jogador, p. 213. Os preços do motor são sempre em Peças de Cobre."""

from collections.abc import Mapping

# Valor de cada moeda em Peças de Cobre.
VALOR = {"pl": 1000, "po": 100, "pe": 50, "pp": 10, "pc": 1}
# Ordem em que as moedas saem da bolsa. A Peça de Ouro é a moeda principal do jogo.
ORDEM_DE_GASTO = ("po", "pl", "pe", "pp", "pc")
TROCO = ("po", "pp", "pc")


class DinheiroInsuficiente(ValueError):
    pass


def total(moedas: Mapping[str, int]) -> int:
    return sum(moedas[tipo] * valor for tipo, valor in VALOR.items())


def pagar(moedas: Mapping[str, int], preco: int) -> dict[str, int]:
    """Usa as moedas que cabem no preço. Se faltar, troca a menor moeda que resolve."""
    if total(moedas) < preco:
        raise DinheiroInsuficiente(
            f"Custa {escrever(preco)}, e o personagem tem {escrever(total(moedas))}."
        )
    resto = preco
    depois = dict(moedas)
    for tipo in ORDEM_DE_GASTO:
        usadas = min(depois[tipo], resto // VALOR[tipo])
        depois[tipo] -= usadas
        resto -= usadas * VALOR[tipo]
    if resto:
        # Toda moeda que sobrou vale mais do que o resto.
        trocada = min((tipo for tipo in VALOR if depois[tipo]), key=VALOR.__getitem__)
        depois[trocada] -= 1
        depois = receber(depois, VALOR[trocada] - resto)
    return depois


def receber(moedas: Mapping[str, int], quantia: int) -> dict[str, int]:
    depois = dict(moedas)
    for tipo in TROCO:
        depois[tipo] += quantia // VALOR[tipo]
        quantia %= VALOR[tipo]
    return depois


def escrever(quantia: int) -> str:
    """1525 vira "15 PO, 2 PP e 5 PC"."""
    partes = []
    for tipo in TROCO:
        numero, quantia = divmod(quantia, VALOR[tipo])
        if numero:
            partes.append(f"{numero:,} {tipo.upper()}".replace(",", "."))
    if not partes:
        return "0 PO"
    return " e ".join(filter(None, [", ".join(partes[:-1]), partes[-1]]))

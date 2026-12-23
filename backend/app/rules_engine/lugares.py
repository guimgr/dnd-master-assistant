"""Tamanho de assentamentos e cômodos de masmorra. Livro do Mestre, p. 58 e 78."""

from app.rules_engine.base import Ref

REF_ASSENTAMENTO = Ref("dmg", 58)
REF_COMODO = Ref("dmg", 78)

# População e valor em PO do item mais caro à venda.
ASSENTAMENTOS = {
    "Aldeia": ("Até 500", 20),
    "Vila": ("501 a 5.000", 2_000),
    "Cidade": ("5.001 e superior", 200_000),
}
# As categorias gerais da p. 78. O livro descreve, mas não dá uma tabela de sorteio.
COMODOS = (
    "Alojamento", "Área de trabalho", "Área subterrânea natural", "Cofre", "Cripta",
    "Posto de guarda", "Santuário",
)  # fmt: skip
# Níveis de aventura, p. 106 a 108.
ESTAGIOS = ((1, 4), (5, 10), (11, 16), (17, 20))


def estagio(nivel: int) -> tuple[int, int]:
    return next(faixa for faixa in ESTAGIOS if nivel <= faixa[1])

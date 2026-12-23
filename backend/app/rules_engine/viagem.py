"""Viagens por estágios. Livro do Mestre, p. 36 a 41 e 66 a 67; Livro do Jogador, p. 20.

As tabelas deste arquivo são conferidas com o livro em tests/test_motor_com_livro.py.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from math import floor

from app.rules_engine.base import Ref, phb
from app.rules_engine.sorteio import Dado, jogar

REF_TERRENO = Ref("dmg", 38)
REF_DESAFIOS = Ref("dmg", 40)
REF_RITMO = phb(20)

# Livro do Jogador, p. 20: quilômetros por dia de 8 horas.
RITMOS = {"Lento": 27, "Normal": 36, "Rápido": 45}
HORAS_POR_DIA = 8


@dataclass(frozen=True)
class Terreno:
    # Vazio quando depende do veículo.
    ritmo: str | None
    # Em metros.
    encontro: str
    forragear: int
    orientar: int
    procurar: int


TERRENOS = {
    "Aquático": Terreno(None, "6d6 × 3", 15, 10, 15),
    "Ártico": Terreno("Rápido", "6d6 × 3", 20, 10, 10),
    "Colina": Terreno("Normal", "2d10 × 3", 15, 10, 15),
    "Deserto": Terreno("Normal", "6d6 × 3", 20, 10, 10),
    "Floresta": Terreno("Normal", "2d8 × 3", 10, 15, 15),
    "Litoral": Terreno("Normal", "2d10 × 3", 10, 5, 15),
    "Montanha": Terreno("Lento", "4d10 × 3", 20, 15, 20),
    "Pântano": Terreno("Lento", "2d8 × 3", 10, 15, 20),
    "Pradaria": Terreno("Rápido", "6d6 × 3", 15, 5, 15),
    "Subterrâneo": Terreno("Normal", "2d6 × 3", 20, 10, 20),
    "Urbano": Terreno("Normal", "2d6 × 3", 20, 15, 15),
}
# p. 38: maior resultado do d20.
TEMPERATURA = ((14, 0), (17, -1), (20, 1))
VENTO = ((12, "Nenhum"), (17, "Fraco"), (20, "Forte"))
PRECIPITACAO = ((12, "Nenhuma"), (17, "Fraca"), (20, "Forte"))
# Livro do Jogador, p. 366 e 367: litros de água e quilos de comida por dia.
AGUA = {
    "Minúsculo": 1.25, "Pequeno": 4, "Médio": 4, "Grande": 16, "Enorme": 60, "Colossal": 240,
}  # fmt: skip
COMIDA = {
    "Minúsculo": 0.125, "Pequeno": 0.5, "Médio": 0.5, "Grande": 2, "Enorme": 8, "Colossal": 32,
}  # fmt: skip
# p. 40: o que cada unidade encontrada vale.
QUILOS_ACHADOS, LITROS_ACHADOS = 0.5, 4
# Teste, perícia e coluna da tabela de terrenos.
DESAFIOS = {
    "orientar": ("Orientação", "sobrevivencia", "orientar"),
    "forragear": ("Forragear", "sobrevivencia", "forragear"),
    "procurar": ("Procurar", "percepcao", "procurar"),
    "rastrear": ("Rastrear", "sobrevivencia", "procurar"),
}


@dataclass
class Viajante:
    id: str
    nome: str
    # Com personagem, os números vêm da ficha.
    personagem_id: str | None = None
    # Criaturas iguais, como quatro cavalos de carga.
    quantidade: int = 1
    tamanho: str = "Médio"
    sobrevivencia: int = 0
    percepcao: int = 0
    sabedoria: int = 0


@dataclass
class Clima:
    temperatura: str = "Normal para a estação"
    vento: str = "Nenhum"
    precipitacao: str = "Nenhuma"


@dataclass
class Estagio:
    id: str
    inicio: str = ""
    fim: str = ""
    distancia_km: float = 0
    terreno: str = "Pradaria"
    # "ritmo", "especial" (voo, magia) ou "veiculo"
    movimento: str = "ritmo"
    ritmo: str = "Normal"
    estrada_boa: bool = False
    viajante_lento: bool = False
    equipamento_artico: bool = False
    # Movimento especial: metros por turno.
    deslocamento: float = 18
    ignora_terreno: bool = True
    # Veículo: quilômetros por hora.
    km_h: float = 3
    horas_por_dia: int = HORAS_POR_DIA
    altitude_elevada: bool = False
    clima: Clima | None = None
    atraso_pct: int = 0
    atraso_horas: float = 0
    forragearam: list[str] = field(default_factory=list)
    notas: str = ""
    concluido: bool = False
    registro: list[str] = field(default_factory=list)


@dataclass
class Viagem:
    viajantes: list[Viajante] = field(default_factory=list)
    estagios: list[Estagio] = field(default_factory=list)
    contar_suprimentos: bool = True
    comida_kg: float = 0
    agua_l: float = 0
    notas: str = ""


@dataclass(frozen=True)
class Andamento:
    # O ritmo que vale depois do terreno. Vazio em veículo.
    ritmo: str | None
    km_por_dia: float
    horas: float
    dias: float
    # CD da salvaguarda de Constituição ao fim de cada hora além da 8ª.
    cds_prolongada: list[int]
    cds: dict[str, int]
    encontro: str
    avisos: list[str]


@dataclass(frozen=True)
class Teste:
    dados: list[int]
    total: int
    cd: int

    @property
    def sucesso(self) -> bool:
        return self.total >= self.cd


def _faixa(tabela, valor: int):
    return next(resultado for maximo, resultado in tabela if valor <= maximo)


def ritmo_maximo(estagio: Estagio) -> str | None:
    ordem = list(RITMOS)
    maximo = TERRENOS[estagio.terreno].ritmo
    if estagio.viajante_lento:
        return ordem[0]
    if maximo is None:
        return None
    # p. 38: o ritmo rápido no ártico pede equipamento, como esquis.
    if estagio.terreno == "Ártico" and not estagio.equipamento_artico:
        maximo = "Normal"
    if estagio.estrada_boa:
        maximo = ordem[min(ordem.index(maximo) + 1, len(ordem) - 1)]
    return maximo


def _ritmo(estagio: Estagio) -> str | None:
    if estagio.movimento == "veiculo":
        return None
    if estagio.movimento == "especial" and estagio.ignora_terreno:
        return estagio.ritmo
    ordem = list(RITMOS)
    maximo = ritmo_maximo(estagio) or ordem[-1]
    return min(estagio.ritmo, maximo, key=ordem.index)


def _por_dia(estagio: Estagio, ritmo: str | None) -> float:
    horas = estagio.horas_por_dia
    if ritmo is None:
        return estagio.km_h * horas
    if estagio.movimento == "ritmo":
        return RITMOS[ritmo] * horas / HORAS_POR_DIA
    # p. 39
    normal = estagio.deslocamento / 2 * horas
    return {"Lento": floor(normal * 2 / 3), "Normal": normal, "Rápido": floor(normal * 4 / 3)}[
        ritmo
    ]


def andar(estagio: Estagio) -> Andamento:
    terreno = TERRENOS[estagio.terreno]
    ritmo = _ritmo(estagio)
    por_dia = _por_dia(estagio, ritmo)
    horas = estagio.distancia_km / por_dia * estagio.horas_por_dia if por_dia else 0
    horas = horas * (1 + estagio.atraso_pct / 100) + estagio.atraso_horas
    return Andamento(
        ritmo=ritmo,
        km_por_dia=round(por_dia, 1),
        horas=round(horas, 1),
        dias=round(horas / estagio.horas_por_dia, 2),
        cds_prolongada=_prolongada(estagio),
        cds={
            "forragear": terreno.forragear,
            "orientar": terreno.orientar,
            "procurar": terreno.procurar,
            "rastrear": terreno.procurar,
        },
        encontro=f"{terreno.encontro} metros",
        avisos=_avisos(estagio, ritmo),
    )


def _prolongada(estagio: Estagio) -> list[int]:
    """p. 38. Quem viaja em veículo não está andando."""
    if estagio.movimento != "ritmo":
        return []
    # p. 66: em altitude elevada cada hora conta como duas.
    peso = 2 if estagio.altitude_elevada else 1
    contadas = (hora * peso for hora in range(1, estagio.horas_por_dia + 1))
    return [10 + hora - HORAS_POR_DIA for hora in contadas if hora > HORAS_POR_DIA]


def _avisos(estagio: Estagio, ritmo: str | None) -> list[str]:
    avisos = []
    if ritmo and ritmo != estagio.ritmo:
        avisos.append(f"O ritmo cai para {ritmo.lower()} neste terreno (Mestre, p. 38).")
    if estagio.terreno == "Aquático" and estagio.movimento == "ritmo":
        avisos.append("Na água, a viagem depende do veículo (Mestre, p. 38).")
    if ritmo == "Rápido":
        avisos.append("Desvantagem em Percepção, Sobrevivência e Furtividade (Jogador, p. 20).")
    elif ritmo == "Normal":
        avisos.append("Desvantagem em Furtividade (Jogador, p. 20).")
    elif ritmo == "Lento":
        avisos.append("Vantagem em Percepção e Sobrevivência (Jogador, p. 20).")
    clima = estagio.clima or Clima()
    if clima.precipitacao == "Forte":
        avisos.append(
            "Chuva ou neve forte: área parcialmente obscurecida e Desvantagem em Percepção"
            " (Mestre, p. 67)."
        )
    if clima.vento == "Forte":
        avisos.append("Vento forte: Desvantagem em ataques à distância com armas (Mestre, p. 67).")
    return avisos


def sortear_clima(dado: Dado) -> Clima:
    """p. 38: um d20 para cada coluna."""
    sinal = _faixa(TEMPERATURA, dado(20))
    temperatura = Clima.temperatura
    if sinal:
        graus = jogar("1d4 × 5", dado).total
        temperatura = f"{graus} °C mais {'quente' if sinal > 0 else 'frio'} que o normal"
    return Clima(temperatura, _faixa(VENTO, dado(20)), _faixa(PRECIPITACAO, dado(20)))


def testar(
    estagio: Estagio, desafio: str, modificador: int, dado: Dado,
    *, vantagem: int = 0, total: int | None = None,
) -> Teste:  # fmt: skip
    """O ritmo e a chuva já entram na conta. `total` é o resultado de quem jogou na mesa."""
    _, pericia, coluna = DESAFIOS[desafio]
    cd = getattr(TERRENOS[estagio.terreno], coluna)
    if total is not None:
        return Teste([], total, cd)
    a_favor = vantagem > 0
    contra = vantagem < 0
    ritmo = _ritmo(estagio)
    a_favor |= ritmo == "Lento"
    contra |= ritmo == "Rápido"
    if pericia == "percepcao" and estagio.clima and estagio.clima.precipitacao == "Forte":
        contra = True
    dados = [dado(20) for _ in range(1 if a_favor == contra else 2)]
    return Teste(dados, (max if a_favor else min)(dados) + modificador, cd)


def perder_rumo(dado: Dado) -> int:
    """p. 40: quantos por cento o estágio aumenta."""
    return dado(6) * 10


def achar_suprimentos(sabedoria: int, dias: float, dado: Dado) -> tuple[float, float]:
    """p. 40: quilos e litros. Um estágio menor que um dia rende o de um dia."""
    vezes = max(1, dias)
    comida = max(0, dado(6) + sabedoria) * QUILOS_ACHADOS * vezes
    agua = max(0, dado(6) + sabedoria) * LITROS_ACHADOS * vezes
    return round(comida, 2), round(agua, 2)


def necessidade(viajantes: Sequence[Viajante]) -> tuple[float, float]:
    """Quilos de comida e litros de água por dia para o grupo inteiro."""
    return (
        sum(COMIDA[item.tamanho] * item.quantidade for item in viajantes),
        sum(AGUA[item.tamanho] * item.quantidade for item in viajantes),
    )


def concluir(viagem: Viagem, estagio: Estagio) -> list[str]:
    """Gasta comida e água do estágio e diz o que faltou."""
    dias = andar(estagio).dias
    estagio.concluido = True
    linhas = [f"Estágio concluído em {_numero(dias)} {'dia' if dias == 1 else 'dias'} de viagem."]
    if viagem.contar_suprimentos and viagem.viajantes:
        comida, agua = (round(por_dia * dias, 2) for por_dia in necessidade(viagem.viajantes))
        linhas.append(f"Consumo: {_numero(comida)} kg de comida e {_numero(agua)} L de água.")
        if agua > viagem.agua_l:
            linhas.append(
                f"Faltaram {_numero(agua - viagem.agua_l)} L de água. Quem bebe menos do que"
                " precisa em um dia ganha 1 nível de Exaustão ao fim dele (Jogador, p. 366)."
            )
        if comida > viagem.comida_kg:
            linhas.append(
                f"Faltaram {_numero(comida - viagem.comida_kg)} kg de comida. Quem come menos da"
                " metade faz uma salvaguarda de Constituição CD 10 ou ganha 1 nível de Exaustão"
                " (Jogador, p. 367)."
            )
        viagem.comida_kg = round(max(0, viagem.comida_kg - comida), 2)
        viagem.agua_l = round(max(0, viagem.agua_l - agua), 2)
    estagio.registro += linhas
    return linhas


def _numero(valor: float) -> str:
    return f"{round(valor, 2):g}".replace(".", ",")

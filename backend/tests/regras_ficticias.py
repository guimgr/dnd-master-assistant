"""Catálogo inventado para testar o motor. Nenhum texto daqui vem dos livros oficiais.

As chaves e os nomes de características são os reais, porque é por eles que o motor acha os efeitos.
"""

from app.rules_engine.base import Ref
from app.rules_engine.catalogo import Catalogo, Registro

NIVEIS = range(1, 21)
TALENTO_EM = {4, 8, 12, 16}


def registro(categoria, sufixo, nome, dados, pagina=1, **extra):
    chave = f"phb:{categoria}:{sufixo}"
    return Registro(chave, nome, categoria, Ref("phb", pagina), dados, **extra)


def progressao(colunas):
    """Tabela de níveis. `colunas` leva o nome da coluna à função que dá o valor do nível."""
    linhas = [
        [
            str(nivel),
            "",
            "Aumento no Valor de Atributo" if nivel in TALENTO_EM else "—",
            *(str(valor(nivel)) for valor in colunas.values()),
        ]
        for nivel in NIVEIS
    ]
    return {
        "tipo": "tabela",
        "titulo": "",
        "colunas": ["Nível", "Bônus de Proficiência", "Características", *colunas],
        "linhas": linhas,
    }


def caracteristica(nivel, nome, texto="Texto de teste."):
    return {"nivel": nivel, "nome": nome, "texto": texto}


def classe(sufixo, nome, dado, salvaguardas, caracteristicas, colunas, **extra):
    dados = {
        "dado_vida": dado,
        "atributo_primario": "Força",
        "salvaguardas": salvaguardas,
        "pericias": "Escolha 2: Atletismo, Percepção ou Religião",
        "armas": "Armas Simples",
        "armaduras": "Nenhuma",
        "ferramentas": None,
        "equipamento_inicial": "Escolha A ou B: (A) 2 Porretes, Peitoral e 5 PO; ou (B) 60 PO",
        "progressao": progressao(colunas),
        "caracteristicas": caracteristicas,
        "subclasses": [],
    }
    return registro("classe", sufixo, nome, dados | extra, 50)


def equipamento(sufixo, nome, tipo, **dados):
    base = {
        "tipo": tipo, "custo": "1 PO", "custo_pc": 100, "peso": "2 kg", "dano": None,
        "tipo_dano": None, "propriedades": [], "maestria": None, "classe_armadura": None,
        "forca_minima": None, "desvantagem_furtividade": None, "detalhes": {},
    }  # fmt: skip
    return registro("equipamento", sufixo, nome, base | dados, 215)


def arma(sufixo, nome, tipo, dano, *propriedades):
    return equipamento(
        sufixo, nome, f"Armas {tipo}", dano=dano, tipo_dano="Contundente",
        propriedades=list(propriedades), maestria="Derrubar",
    )  # fmt: skip


def armadura(sufixo, nome, tipo, ca, **dados):
    return equipamento(sufixo, nome, tipo, classe_armadura=ca, **dados)


def magia(sufixo, circulo, *classes, **dados):
    base = {
        "circulo": circulo, "escola": "Ilusão", "classes": list(classes),
        "tempo_conjuracao": "Ação", "ritual": False, "alcance": "Toque", "verbal": True,
        "somatico": False, "material": None, "duracao": "Instantânea", "concentracao": False,
    }  # fmt: skip
    return registro("magia", sufixo, sufixo.replace("-", " ").title(), base | dados, 240)


def talento(sufixo, nome, categoria, pre_requisito=None, beneficios=(), repetivel=False):
    dados = {
        "categoria": categoria,
        "pre_requisito": pre_requisito,
        "repetivel": repetivel,
        "beneficios": [{"nome": titulo, "texto": texto} for titulo, texto in beneficios],
    }
    return registro("talento", sufixo, nome, dados, 200)


def _espacos(nivel, circulo):
    return 2 if nivel >= 2 * circulo - 1 else "—"


def montar_catalogo() -> Catalogo:
    espacos = {
        f"Espaços de Magia por Círculo de Magia: {circulo}": (lambda n, c=circulo: _espacos(n, c))
        for circulo in range(1, 4)
    }
    return Catalogo(
        [
            classe(
                "barbaro", "Bárbaro", 12, ["Força", "Constituição"],
                [
                    caracteristica(1, "Fúria"),
                    caracteristica(1, "Defesa sem Armadura"),
                    caracteristica(3, "Subclasse de Bárbaro"),
                    caracteristica(5, "Movimento Rápido"),
                    caracteristica(20, "Campeão Primitivo"),
                ],
                {"Fúrias": lambda n: 2 if n < 3 else 3, "Dano da Fúria": lambda n: "+2"},
                armaduras="Armaduras Leve e Média e Escudos", armas="Armas Simples e Marciais",
            ),
            classe(
                "mago", "Mago", 6, ["Inteligência", "Sabedoria"],
                [
                    caracteristica(
                        1, "Conjuração", "Inteligência é seu atributo de conjuração de teste."
                    ),
                    caracteristica(1, "Recuperação Arcana"),
                ],
                {"Truques": lambda n: 1, "Magias Preparadas": lambda n: 1 + n, **espacos},
            ),
            classe(
                "monge", "Monge", 8, ["Força", "Destreza"],
                [
                    caracteristica(1, "Artes Marciais"),
                    caracteristica(1, "Defesa sem Armadura"),
                    caracteristica(2, "Movimento sem Armadura"),
                ],
                {
                    "Artes Marciais": lambda n: "1d6" if n < 5 else "1d8",
                    "Movimento sem Armadura": lambda n: "—" if n < 2 else "+3 m",
                },
            ),
            registro(
                "subclasse", "trilha-de-teste", "Trilha de Teste",
                {
                    "classe": "Bárbaro",
                    "lema": "Teste",
                    "caracteristicas": [
                        caracteristica(
                            3, "Grito",
                            "Você grita um número de vezes igual ao seu Bônus de Proficiência e"
                            " restaura todos os usos quando completa um Descanso Longo.",
                        ),
                        caracteristica(
                            6, "Sussurro",
                            "Após usar, você não pode fazê-lo novamente até completar um Descanso"
                            " Curto ou Longo.",
                        ),
                    ],
                },
                55,
            ),
            registro(
                "especie", "anao", "Anão",
                {
                    "tipo_criatura": "Humanoide",
                    "tamanho": "Médio (teste)",
                    "deslocamento": "9 metros",
                    "tracos": [
                        {"nome": "Tenacidade Anã", "texto": "Teste."},
                        {
                            "nome": "Visão no Escuro",
                            "texto": "Você tem Visão no Escuro com um alcance de 36 metros.",
                        },
                    ],
                },
                187,
            ),
            registro(
                "antecedente", "padeiro", "Padeiro",
                {
                    "atributos": ["Força", "Constituição", "Sabedoria"],
                    "talento": "Vigoroso",
                    "pericias": ["Percepção", "História"],
                    "ferramentas": "Pá de Forno",
                    "equipamento": "Escolha A ou B: (A) Pá de Forno, Farinha, 8 PO; ou (B) 50 PO",
                },
                180,
            ),
            talento("vigoroso", "Vigoroso", "Origem"),
            talento("defensivo", "Defensivo", "Estilo de Luta", "Característica Estilo de Luta"),
            talento(
                "aumento-no-valor-de-atributo", "Aumento no Valor de Atributo", "Geral",
                "Nível 4 ou superior", repetivel=True,
            ),
            talento(
                "forcudo", "Forçudo", "Geral", "Nível 4 ou superior, Força 13 ou superior",
                [("Aumento no Valor de Atributo", "Aumente sua Força em 1, até no máximo 20.")],
            ),
            talento("dadiva-de-teste", "Dádiva de Teste", "Dádiva Épica", "Nível 19 ou superior"),
            arma("porrete", "Porrete", "Simples Corpo a Corpo", "1d4", "Leve"),
            arma("florete", "Florete", "Marciais Corpo a Corpo", "1d8", "Acuidade"),
            arma("tronco", "Tronco", "Marciais Corpo a Corpo", "2d6", "Duas Mãos", "Pesada"),
            arma("bastao", "Bastão", "Marciais Corpo a Corpo", "1d8", "Versátil (1d10)"),
            arma(
                "estilingue", "Estilingue", "Simples à Distância", "1d4",
                "Munição (Alcance 9/36; Bala)",
            ),
            armadura("peitoral", "Peitoral", "Armadura Média", "14 + modificador de Des (máx. 2)"),
            armadura("lona", "Lona", "Armadura Leve", "11 + modificador de Des"),
            armadura(
                "chapa", "Chapa", "Armadura Pesada", "18", forca_minima=15,
                desvantagem_furtividade=True,
            ),
            armadura("escudo", "Escudo", "Escudo", "+2"),
            equipamento("pa-de-forno", "Pá de Forno", "Ferramenta"),
            equipamento("bolinhas", "Bolinhas", "Munição", detalhes={"Quant.": "20"}),
            magia("faisca", 0, "Mago"),
            magia("bolha", 1, "Mago"),
            magia("neblina-doce", 1, "Mago"),
            magia("espelho-falso", 1, "Mago"),
            magia("cera-quente", 1, "Mago"),
            magia("vento-morno", 1, "Mago"),
            magia("sopa-eterna", 1, "Mago"),
            magia("ponte-de-mel", 2, "Mago"),
            magia("reza-forte", 1, "Clérigo"),
        ]
    )  # fmt: skip

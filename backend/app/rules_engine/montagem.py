"""Monta o personagem na ordem do livro: origem, classe nível a nível e escolhas de cada passo.

Cada escolha tem um identificador fixo, como "classe.pericias" ou "nivel.4.talento". O que a pessoa
selecionou só vale se continuar permitido; o que deixou de valer vira um problema, e não some.
"""

import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace

from app.rules_engine.base import (
    ATRIBUTOS,
    PERICIAS,
    Parcela,
    Ref,
    bonus_proficiencia,
    modificador,
    phb,
)
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.tipos import (
    Caracteristica,
    Escolha,
    Ficha,
    FiltroMagias,
    MagiaFicha,
    Opcao,
    Pendencia,
    Recurso,
    Treinamento,
)

NOMES_ATRIBUTO = "|".join(ATRIBUTOS)
REQUISITO_ATRIBUTO = re.compile(rf"((?:(?:{NOMES_ATRIBUTO})(?:, | ou )?)+) (\d+) ou superior")
REQUISITO_NIVEL = re.compile(r"Nível (\d+)(?: ou superior)?")
REQUISITO_TREINO = re.compile(r"Treinamento com (?:Armadura )?(Leve|Média|Pesada|Escudo)")
OUTRAS_FERRAMENTAS = {"Ferramentas de Navegador", "Ferramentas de Ladrão"}
MUITAS = 99
NIVEL_SUBCLASSE = 3


@dataclass
class ClasseMontada:
    """Uma classe do personagem durante a montagem."""

    registro: Registro
    # Níveis do personagem ganhos nesta classe, em ordem.
    niveis: list[int]
    subclasse_escolhida: str | None
    # As escolhas da classe inicial não levam prefixo; as das outras, sim: "mago/classe.pericias".
    prefixo: str = ""
    subclasse: Registro | None = None
    atributo_conjuracao: str | None = None
    marcas: set[str] = field(default_factory=set)

    @property
    def nome(self) -> str:
        return self.registro.nome


class Montagem:
    def __init__(self, ficha: Ficha, catalogo: Catalogo) -> None:
        self.ficha = ficha
        self.catalogo = catalogo
        self.nivel_total = ficha.nivel
        # Nível que está sendo montado: o talento do nível 4 é avaliado como era no nível 4.
        self.nivel_atual = 1
        self.bonus = bonus_proficiencia(ficha.nivel)
        self.classes = _separar_classes(ficha, catalogo)
        # Classe cujas características estão sendo aplicadas. Vazio em espécie e talentos.
        self._atual: ClasseMontada | None = None
        self.especie = catalogo.abrir(ficha.especie, "especie")
        self.antecedente = catalogo.abrir(ficha.antecedente, "antecedente")

        # Um atributo ainda não definido conta como 10, que não soma nem subtrai.
        self.atributos: dict[str, list[Parcela]] = {
            nome: [Parcela("Valor inicial", ficha.atributos.get(nome) or 10, phb(38))]
            for nome in ATRIBUTOS
        }
        self.salvaguardas: dict[str, tuple[str, Ref]] = {}
        self.pericias: dict[str, tuple[str, Ref]] = {}
        self.especializacoes: dict[str, tuple[str, Ref]] = {}
        self.meia_proficiencia: Ref | None = None
        self.armas: list[Treinamento] = []
        self.armaduras: list[Treinamento] = []
        self.ferramentas: list[Treinamento] = []
        self.idiomas: list[Treinamento] = [Treinamento("Comum", "Todos os personagens")]
        self.maestrias: list[str] = []
        self.armas_de_pacto: list[str] = []
        self.talentos: list[str] = []
        self.marcas: set[str] = set()
        self.tamanho: str | None = None
        self.visao_escuro = 0
        self.sentidos: list[str] = []
        self.outros_deslocamentos: list[str] = []
        self.resistencias: list[str] = []
        self.atributo_especie: str | None = None
        # Fórmulas de CA sem armadura: atributo, se exige não usar Escudo, nome e referência.
        self.defesas: list[tuple[str, bool, str, Ref]] = []
        # Células da tabela da classe usadas depois, no cálculo dos ataques.
        self.dados: dict[str, str] = {}
        self.bonus_parcelas: dict[str, list[Parcela]] = {}
        self.magias: list[MagiaFicha] = []
        self.conjuracoes: dict[str, str] = {}
        self.recursos: list[Recurso] = []
        self.caracteristicas: list[Caracteristica] = []
        self.escolhas: list[Escolha] = []
        self.pendencias: list[Pendencia] = []
        # Talento que acompanha o antecedente pode vir com a lista de magias já definida.
        self.lista_do_antecedente: str | None = None
        # Identificador da escolha e atributo aumentado do talento em aplicação.
        self.talento_atual: tuple[str, str | None] = ("", None)
        # Características das quais a leitura genérica do texto tirou algum número.
        self.lidas: set[tuple[str, str]] = set()
        # Contas que dependem dos atributos finais.
        self._ao_final: list[tuple[ClasseMontada | None, Callable[[], None]]] = []
        self._donos_de_recurso: dict[str, ClasseMontada | None] = {}

    # Classe em aplicação

    @contextmanager
    def na_classe(self, classe: ClasseMontada | None) -> Iterator[None]:
        """Dentro do bloco, nível, tabela e escolhas são os da classe dada."""
        anterior, self._atual = self._atual, classe
        try:
            yield
        finally:
            self._atual = anterior

    @property
    def multiclasse(self) -> bool:
        return len(self.classes) > 1

    @property
    def nivel(self) -> int:
        """Nível na classe em aplicação. Fora de uma classe, o nível do personagem."""
        return len(self._atual.niveis) if self._atual else self.nivel_total

    @property
    def classe(self) -> Registro | None:
        """Classe em aplicação. Fora de uma classe, a inicial."""
        atual = self._atual or next(iter(self.classes), None)
        return atual.registro if atual else None

    @property
    def subclasse(self) -> Registro | None:
        return self._atual.subclasse if self._atual else None

    @property
    def atributo_conjuracao(self) -> str | None:
        return self._atual.atributo_conjuracao if self._atual else None

    def conjurar_com(self, atributo: str) -> None:
        self._atual.atributo_conjuracao = atributo

    @property
    def marcas_da_classe(self) -> set[str]:
        """O que só interessa à própria classe, como as regras de magia dela."""
        return self._atual.marcas

    def abrir_subclasse(self) -> None:
        """A subclasse vem no nível 3 da classe."""
        atual = self._atual
        if len(atual.niveis) < NIVEL_SUBCLASSE:
            return
        subclasse = self.catalogo.abrir(atual.subclasse_escolhida, "subclasse")
        if subclasse is None:
            texto = f"Escolha uma subclasse de {atual.nome}."
        elif subclasse.dados["classe"] != atual.nome:
            texto = f"{subclasse.nome} não é uma subclasse de {atual.nome}."
        else:
            atual.subclasse = subclasse
            return
        self.pendencias.append(Pendencia("classe", texto))

    def id(self, id: str) -> str:
        """Identificador completo da escolha, com o prefixo da classe em aplicação."""
        prefixo = self._atual.prefixo if self._atual else ""
        return id if id.startswith(prefixo) else prefixo + id

    def selecionadas(self, id: str) -> list[str]:
        return self.ficha.escolhas.get(self.id(id), [])

    def adiar(self, conta: Callable[[], None]) -> None:
        """Guarda uma conta que depende dos atributos finais."""
        self._ao_final.append((self._atual, conta))

    def concluir(self) -> None:
        for classe, conta in self._ao_final:
            with self.na_classe(classe):
                conta()

    # Consulta

    def valor(self, atributo: str) -> int:
        return int(sum(item.valor for item in self.atributos[atributo]))

    def mod(self, atributo: str) -> int:
        return modificador(self.valor(atributo))

    def coluna(self, *nomes: str, nivel: int | None = None) -> str:
        """Célula da tabela de níveis da classe. Vazio se a classe não tem a coluna."""
        if self.classe is None:
            return ""
        tabela = self.classe.dados["progressao"]
        for posicao, coluna in enumerate(tabela["colunas"]):
            if coluna in nomes:
                valor = tabela["linhas"][(nivel or self.nivel) - 1][posicao]
                return "" if valor == "—" else valor
        return ""

    def numero(self, *nomes: str) -> int:
        encontrado = re.search(r"\d+", self.coluna(*nomes))
        return int(encontrado[0]) if encontrado else 0

    def ferramentas_artesao(self) -> list[str]:
        return [
            item.nome
            for item in self.catalogo.listar("equipamento")
            if item.dados["tipo"] == "Ferramenta"
            and item.nome.startswith(("Ferramentas", "Suprimentos", "Utensílios"))
            and item.nome not in OUTRAS_FERRAMENTAS
        ]

    def variantes(self, ferramenta: str) -> list[str]:
        """Instrumentos e jogos ficam em uma linha só: "Alaúde (35 PO, 1 kg), Flauta (...)"."""
        registro = self.catalogo.por_nome("equipamento", ferramenta)
        texto = registro.dados["detalhes"].get("Variantes", "") if registro else ""
        return [nome.strip() for nome in re.findall(r"([^,()][^()]*?) \([^)]*\)", texto)]

    def ajustes(self, alvo: str) -> list[Parcela]:
        return [
            Parcela(item.motivo or "Ajuste manual", item.valor)
            for item in self.ficha.ajustes
            if item.alvo == alvo
        ]

    def proficiente(self, arma: Registro) -> bool:
        tipo = arma.dados["tipo"]
        propriedades = {item.split(" (")[0] for item in arma.dados["propriedades"]}
        nomes = {item.nome for item in self.armas}
        if "Simples" in tipo:
            return "Armas Simples" in nomes
        if "Armas Marciais" in nomes:
            return True
        # Ladino e Monge sabem usar só parte das armas marciais.
        return (
            "Armas Marciais com Acuidade ou Leve" in nomes
            and bool(propriedades & {"Acuidade", "Leve"})
        ) or ("Armas Marciais com Leve" in nomes and "Leve" in propriedades)

    # Escolhas

    def escolher(
        self,
        id: str,
        etapa: str,
        titulo: str,
        quantidade: int,
        opcoes: list[Opcao] | None = None,
        *,
        magias: FiltroMagias | None = None,
        ajuda: str = "",
        ref: Ref | None = None,
        opcional: bool = False,
        ja_tem: set[str] = frozenset(),
    ) -> list[str]:
        """Registra a escolha e devolve só as seleções que valem."""
        id = self.id(id)
        if self.multiclasse and self._atual and self._atual.nome not in titulo:
            titulo = f"{titulo} ({self._atual.nome})"
        if magias is not None:
            magias = replace(magias, excluidas=sorted(ja_tem))
        por_valor = {opcao.valor: opcao for opcao in opcoes or []}
        # Sem nada disponível, não há o que cobrar. Exemplo: todos os atributos já em 20.
        opcional = opcional or not (magias or any(item.disponivel for item in por_valor.values()))
        validas: list[str] = []
        problemas: list[str] = []
        excesso = False
        for valor in self.ficha.escolhas.get(id, []):
            repetivel = valor in por_valor and por_valor[valor].repetivel
            if valor in validas and not repetivel:
                continue
            nome = self.catalogo.nome(valor)
            motivo = None
            if magias is not None:
                motivo = self.recusa_magia(valor, magias)
            elif valor not in por_valor:
                motivo = "não é mais uma opção aqui"
            elif not por_valor[valor].disponivel:
                motivo = por_valor[valor].motivo or "não está disponível"
            if motivo:
                problemas.append(f"{nome}: {motivo.rstrip('.')}.")
            elif len(validas) >= quantidade:
                excesso = True
            else:
                validas.append(valor)
        if excesso:
            problemas.append(f"Há escolhas a mais. O limite é {quantidade}.")
        self.escolhas.append(
            Escolha(
                id, etapa, titulo, quantidade, list(self.ficha.escolhas.get(id, [])), opcoes,
                magias, ajuda, ref, opcional, problemas,
            )
        )  # fmt: skip
        falta = quantidade - len(validas)
        if problemas:
            self.pendencias += [Pendencia(etapa, f"{titulo}. {texto}") for texto in problemas]
        elif falta > 0 and not opcional:
            total = "" if quantidade == 1 else f" ({len(validas)} de {quantidade})"
            self.pendencias.append(Pendencia(etapa, f"Falta escolher: {titulo}{total}."))
        return validas

    def recusa_magia(self, chave: str, filtro: FiltroMagias) -> str | None:
        magia = self.catalogo.abrir(chave, "magia")
        if magia is None:
            return "não está nos livros importados"
        dados = magia.dados
        if magia.rejeitado:
            return "marcada como errada na Biblioteca"
        if chave in filtro.excluidas:
            return "você já tem esta magia por outra característica"
        if filtro.chaves is not None and chave not in filtro.chaves:
            return "não está no seu livro de magias"
        if not filtro.circulo_minimo <= dados["circulo"] <= filtro.circulo_maximo:
            return "o círculo não é permitido aqui"
        if filtro.classes and not set(filtro.classes) & set(dados["classes"]):
            return f"não está na lista de {' ou '.join(filtro.classes)}"
        if filtro.escolas and dados["escola"] not in filtro.escolas:
            return f"não é da escola {' ou '.join(filtro.escolas)}"
        if filtro.ritual and not dados["ritual"]:
            return "não é um Ritual"
        if filtro.acao and not re.match(r"Ação(?! Bônus)", dados["tempo_conjuracao"]):
            return "o tempo de conjuração não é uma ação"
        return None

    def opcoes_pericia(self, nomes: list[str] | None = None) -> list[Opcao]:
        return [
            Opcao(nome, nome, nome not in self.pericias, self._ja_tem(nome), PERICIAS[nome])
            for nome in nomes or PERICIAS
        ]

    def _ja_tem(self, pericia: str) -> str | None:
        fonte = self.pericias.get(pericia)
        return f"Você já tem esta perícia por {fonte[0]}." if fonte else None

    def opcoes_especializacao(self, nomes: list[str] | None = None) -> list[Opcao]:
        opcoes = []
        for nome in nomes or PERICIAS:
            motivo = None
            if nome not in self.pericias:
                motivo = "Requer proficiência nesta perícia."
            elif nome in self.especializacoes:
                motivo = "Você já tem Especialização nesta perícia."
            opcoes.append(Opcao(nome, nome, motivo is None, motivo))
        return opcoes

    def opcoes_novas(self, nomes: list[str], atuais: list[Treinamento]) -> list[Opcao]:
        fontes = {item.nome: item.origem for item in atuais}
        return [
            Opcao(n, n, n not in fontes, f"Você já tem por {fontes[n]}." if n in fontes else None)
            for n in nomes
        ]

    def opcoes_talento(self, categorias: list[str] | None = None) -> list[Opcao]:
        opcoes = []
        for talento in self.catalogo.listar("talento"):
            dados = talento.dados
            if categorias and dados["categoria"] not in categorias:
                continue
            motivo = self.falta_requisito(dados["pre_requisito"])
            if talento.rejeitado:
                motivo = "Marcado como errado na Biblioteca."
            elif talento.chave in self.talentos and not dados["repetivel"]:
                motivo = "Você já tem este talento."
            opcoes.append(
                Opcao(talento.chave, talento.nome, motivo is None, motivo, dados["categoria"])
            )
        return opcoes

    def falta_requisito(self, texto: str | None) -> str | None:
        """Explica o que falta para cumprir um pré-requisito. Vazio quando está tudo certo."""
        if not texto:
            return None
        faltas = []
        nivel = REQUISITO_NIVEL.search(texto)
        if nivel and self.nivel_atual < int(nivel[1]):
            faltas.append(f"nível {nivel[1]} (você está no {self.nivel_atual})")
        atributo = REQUISITO_ATRIBUTO.search(texto)
        if atributo:
            nomes = [nome for nome in ATRIBUTOS if nome in atributo[1]]
            if max(self.valor(nome) for nome in nomes) < int(atributo[2]):
                atuais = ", ".join(f"{nome} {self.valor(nome)}" for nome in nomes)
                faltas.append(f"{' ou '.join(nomes)} {atributo[2]} (você tem {atuais})")
        treino = REQUISITO_TREINO.search(texto)
        if treino and treino[1] not in {item.nome for item in self.armaduras}:
            faltas.append(f"treinamento com {treino[1]}")
        if "Conjuração" in texto and not any(i.atributo_conjuracao for i in self.classes):
            faltas.append("a característica Conjuração ou Magia de Pacto")
        if "Estilo de Luta" in texto and "estilo_de_luta" not in self.marcas:
            faltas.append("a característica Estilo de Luta")
        return f"Requer {'; '.join(faltas)}." if faltas else None

    # Ganhos

    def aumentar(self, atributo: str, quanto: int, maximo: int, nome: str, ref: Ref) -> None:
        ganho = min(quanto, maximo - self.valor(atributo))
        if ganho > 0:
            self.atributos[atributo].append(Parcela(nome, ganho, ref))

    def somar_em(self, alvo: str, nome: str, valor: float, ref: Ref | None) -> None:
        self.bonus_parcelas.setdefault(alvo, []).append(Parcela(nome, valor, ref))

    def ganhar_pericias(self, nomes: list[str], origem: str, ref: Ref) -> None:
        for nome in nomes:
            self.pericias.setdefault(nome, (origem, ref))

    def especializar(self, nomes: list[str], origem: str, ref: Ref) -> None:
        for nome in nomes:
            self.especializacoes.setdefault(nome, (origem, ref))

    def ganhar_salvaguardas(self, nomes: list[str], origem: str, ref: Ref) -> None:
        for nome in nomes:
            self.salvaguardas.setdefault(nome, (origem, ref))

    @staticmethod
    def treinar(lista: list[Treinamento], nomes: list[str], origem: str) -> None:
        atuais = {item.nome for item in lista}
        lista += [Treinamento(nome, origem) for nome in nomes if nome not in atuais]

    def ganhar_visao(self, metros: int, *, soma: bool = False) -> None:
        self.visao_escuro = self.visao_escuro + metros if soma else max(self.visao_escuro, metros)

    def ganhar_recurso(
        self, nome: str, maximo: int, recarga: str, fonte: Caracteristica, detalhe: str = ""
    ) -> None:
        if nome in self._donos_de_recurso:
            dono = self._donos_de_recurso[nome]
            if dono is None or self._atual is None or dono is self._atual:
                return
            # Duas classes com a mesma característica contam os usos em separado.
            nome = f"{nome} ({self._atual.nome})"
        if maximo > 0 and nome not in self._donos_de_recurso:
            self._donos_de_recurso[nome] = self._atual
            self.recursos.append(Recurso(nome, maximo, recarga, detalhe, fonte.nome, fonte.ref))

    def ganhar_magia(
        self, nome: str, origem: str, atributo: str | None, preparo: str = "sempre"
    ) -> None:
        """Aceita a chave ou o nome. Um nome que o livro grafa de outro jeito fica sem ligação."""
        registro = self.catalogo.abrir(nome, "magia") or self.catalogo.por_nome("magia", nome)
        chave = registro.chave if registro else None
        titulo = registro.nome if registro else nome
        classe = self._atual.nome if self._atual else None
        for posicao, atual in enumerate(self.magias):
            if (atual.chave or atual.nome) == (chave or titulo) and self._mesma_fonte(atual):
                if atual.preparo == "grimorio" and preparo != "grimorio":
                    del self.magias[posicao]
                    break
                return
        circulo = registro.dados["circulo"] if registro else None
        self.magias.append(MagiaFicha(titulo, chave, circulo, origem, atributo, preparo, classe))

    def chaves_preparadas(self) -> set[str]:
        return {
            item.chave
            for item in self.magias
            if item.chave and item.preparo != "grimorio" and self._mesma_fonte(item)
        }

    def _mesma_fonte(self, magia: MagiaFicha) -> bool:
        """p. 44: cada classe prepara as suas magias, e a mesma magia pode estar em duas."""
        return magia.classe is None or self._atual is None or magia.classe == self._atual.nome


def _separar_classes(ficha: Ficha, catalogo: Catalogo) -> list[ClasseMontada]:
    inicial = catalogo.abrir(ficha.classe, "classe")
    if inicial is None:
        return []
    classes = [ClasseMontada(inicial, [], ficha.subclasse)]
    ocupados: set[int] = set()
    for outra in ficha.outras_classes:
        registro = catalogo.abrir(outra.classe, "classe")
        niveis = sorted({n for n in outra.niveis if 1 < n <= ficha.nivel} - ocupados)
        if registro and niveis and all(item.registro is not registro for item in classes):
            ocupados |= set(niveis)
            prefixo = f"{registro.chave.rsplit(':', 1)[1]}/"
            classes.append(ClasseMontada(registro, niveis, outra.subclasse, prefixo))
    classes[0].niveis = [n for n in range(1, ficha.nivel + 1) if n not in ocupados]
    return classes

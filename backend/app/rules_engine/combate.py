"""Classe de Armadura e ataques. Livro do Jogador, p. 40, 213-219 e 362."""

import re
from dataclasses import dataclass

from app.rules_engine.base import Parcela, Resultado, phb, somar
from app.rules_engine.catalogo import Registro
from app.rules_engine.itens_magicos import abrir_magico, funcionando
from app.rules_engine.loja import bonus_magico
from app.rules_engine.montagem import Montagem
from app.rules_engine.tipos import Ataque, Item

FORMULA_CA = re.compile(r"(\d+)(?: \+ modificador de Des(?: \(máx\. (\d+)\))?)?", re.I)
ALCANCE = re.compile(r"Alcance ([\d,]+/[\d,]+)")


@dataclass(frozen=True)
class Peca:
    """Arma, armadura ou escudo do inventário, com o bônus mágico que estiver valendo."""

    item: Item
    registro: Registro
    nome: str
    magico: Registro | None = None
    bonus: int = 0

    def parcelas_magicas(self) -> list[Parcela]:
        return [Parcela(self.nome, self.bonus, self.magico.ref)] if self.bonus else []


@dataclass(frozen=True)
class Vestimenta:
    """Armadura e escudo equipados. treinado_* diz se a pessoa sabe usar."""

    armadura: Peca | None
    escudo: Peca | None
    armas: list[Peca]
    treinado_armadura: bool
    treinado_escudo: bool


def _peca(m: Montagem, item: Item) -> Peca | None:
    if registro := m.catalogo.abrir(item.chave, "equipamento"):
        return Peca(item, registro, registro.nome)
    magico = abrir_magico(m, item)
    registro = m.catalogo.abrir(item.base, "equipamento")
    if magico is None or registro is None:
        return None
    # p. 232: sem sintonização, a peça vale como uma comum.
    bonus = bonus_magico(magico, item.variante) if funcionando(item, magico) else 0
    return Peca(item, registro, item.nome, magico, bonus)


def vestimenta(m: Montagem, alertas: list[str]) -> Vestimenta:
    equipados = [
        peca for item in m.ficha.inventario if item.equipado and (peca := _peca(m, item))
    ]
    tipos = [(peca.registro.dados["tipo"], peca) for peca in equipados]
    armaduras = [peca for tipo, peca in tipos if tipo.startswith("Armadura")]
    escudos = [peca for tipo, peca in tipos if tipo == "Escudo"]
    armas = [peca for tipo, peca in tipos if tipo.startswith("Armas")]
    if len(armaduras) > 1 or len(escudos) > 1:
        alertas.append("Só é possível usar uma armadura e um Escudo de cada vez (p. 219).")
    armadura = next(iter(armaduras), None)
    escudo = next(iter(escudos), None)
    treinos = {item.nome for item in m.armaduras}
    sabe_armadura = armadura is None or armadura.registro.dados["tipo"].split(" ")[1] in treinos
    sabe_escudo = "Escudo" in treinos
    if not sabe_armadura:
        alertas.append(
            f"Sem treinamento com {armadura.nome}: Desvantagem em Testes de D20 de Força e"
            " Destreza, e você não pode conjurar magias (p. 219)."
        )
    if escudo and not sabe_escudo:
        alertas.append("Sem treinamento com Escudo: ele não aumenta a CA (p. 219).")
    if armadura and armadura.registro.dados["desvantagem_furtividade"]:
        alertas.append(f"{armadura.nome}: Desvantagem em testes de Destreza (Furtividade).")
    return Vestimenta(armadura, escudo, armas, sabe_armadura, sabe_escudo)


def classe_armadura(m: Montagem, veste: Vestimenta) -> Resultado:
    destreza = m.mod("Destreza")
    if veste.armadura:
        registro = veste.armadura.registro
        base, limite = FORMULA_CA.match(registro.dados["classe_armadura"]).groups()
        parcelas = [Parcela(registro.nome, int(base), registro.ref)]
        if "Des" in registro.dados["classe_armadura"]:
            maximo = int(limite) if limite else destreza
            agil = "phb:talento:mestre-em-armaduras-medias" in m.talentos
            if limite and agil and m.valor("Destreza") >= 16:
                maximo = 3
            nome = f"Destreza (máx. {maximo})" if limite else "Destreza"
            parcelas.append(Parcela(nome, min(destreza, maximo), registro.ref))
        if "phb:talento:defensivo" in m.talentos:
            parcelas.append(Parcela("Defensivo", 1, phb(209)))
        parcelas += veste.armadura.parcelas_magicas()
    else:
        parcelas = _sem_armadura(m, veste, destreza)
    if veste.escudo and veste.treinado_escudo:
        escudo = veste.escudo.registro
        valor = int(escudo.dados["classe_armadura"])
        parcelas.append(Parcela(escudo.nome, valor, escudo.ref))
        parcelas += veste.escudo.parcelas_magicas()
    parcelas += m.bonus_parcelas.get("ca", [])
    if _livre(veste):
        parcelas += m.bonus_parcelas.get("ca_sem_armadura", [])
    return somar(parcelas + m.ajustes("ca"))


def _sem_armadura(m: Montagem, veste: Vestimenta, destreza: int) -> list[Parcela]:
    """As fórmulas não se somam. Fica a maior."""
    base = [Parcela("Sem armadura", 10, phb(40)), Parcela("Destreza", destreza, phb(40))]
    formulas = [base]
    for atributo, sem_escudo, nome, ref in m.defesas:
        if not (sem_escudo and veste.escudo):
            formulas.append([*base, Parcela(f"{atributo} ({nome})", m.mod(atributo), ref)])
    return max(formulas, key=lambda itens: sum(item.valor for item in itens))


def _lados(dado: str) -> int:
    return int(dado.lower().split("d")[1]) if "d" in dado.lower() else 1


def listar_ataques(m: Montagem, veste: Vestimenta) -> list[Ataque]:
    ataques = []
    vistas = set()
    for item in m.ficha.inventario:
        peca = _peca(m, item)
        if peca is None or not peca.registro.dados["tipo"].startswith("Armas"):
            continue
        versao = (item.chave, peca.registro.chave, item.variante, peca.bonus)
        if versao not in vistas:
            vistas.add(versao)
            ataques.append(_com_arma(m, veste, peca))
    return [*ataques, _desarmado(m, veste)]


def _livre(veste: Vestimenta) -> bool:
    return veste.armadura is None and veste.escudo is None


def _com_arma(m: Montagem, veste: Vestimenta, peca: Peca) -> Ataque:
    arma = peca.registro
    dados = arma.dados
    propriedades = {item.split(" (")[0] for item in dados["propriedades"]}
    distancia = "à Distância" in dados["tipo"]
    marcial_leve = "Marciais" in dados["tipo"] and "Leve" in propriedades
    de_monge = (
        "artes_marciais" in m.dados
        and not distancia
        and ("Simples" in dados["tipo"] or marcial_leve)
        and _livre(veste)
    )
    candidatos = ["Destreza"] if distancia else ["Força"]
    if "Acuidade" in propriedades or de_monge:
        candidatos = ["Força", "Destreza"]
    de_pacto = arma.chave in m.armas_de_pacto
    if de_pacto:
        candidatos.append("Carisma")
    atributo = max(candidatos, key=m.mod)
    notas: list[str] = []
    bonus = [Parcela(atributo, m.mod(atributo), phb(40))]
    if m.proficiente(arma) or de_pacto:
        bonus.append(Parcela("Bônus de Proficiência", m.bonus, phb(40)))
    else:
        notas.append("Sem proficiência: o Bônus de Proficiência não entra.")
    if distancia and "phb:talento:arquearia" in m.talentos:
        bonus.append(Parcela("Arquearia", 2, phb(209)))

    dano = [Parcela(atributo, m.mod(atributo), phb(40))]
    if "phb:talento:duelismo" in m.talentos and not distancia and "Duas Mãos" not in propriedades:
        if [empunhada.registro for empunhada in veste.armas] == [arma]:
            dano.append(Parcela("Duelismo", 2, phb(209)))
        else:
            notas.append("Duelismo: +2 no dano se for a única arma que você empunha.")
    if "Arremesso" in propriedades and "phb:talento:combate-com-armas-de-arremesso" in m.talentos:
        notas.append("Combate com Armas de Arremesso: +2 no dano ao arremessar.")
    if peca.magico:
        if peca.magico.dados["sintonizacao"] and not peca.item.sintonizado:
            notas.append("Sem sintonização: vale como uma arma comum (p. 232).")
        else:
            notas.append("Arma mágica: leia no livro o que mais ela faz.")
    bonus += peca.parcelas_magicas()
    dano += peca.parcelas_magicas()
    dado = dados["dano"]
    if de_monge and _lados(m.dados["artes_marciais"]) > _lados(dado):
        dado = m.dados["artes_marciais"].lower()
        dado = dado if dado[0].isdigit() else f"1{dado}"
    for item in dados["propriedades"]:
        if item.startswith("Versátil") and (maior := re.search(r"\((.+)\)", item)):
            if _lados(maior[1]) > _lados(dado):
                notas.append(f"Com as duas mãos: {maior[1]}.")
    if "ataque_furtivo" in m.dados and (distancia or "Acuidade" in propriedades):
        notas.append(f"Ataque Furtivo: +{m.dados['ataque_furtivo'].lower()} uma vez por turno.")
    exigido = "Destreza" if distancia else "Força"
    if "Pesada" in propriedades and m.valor(exigido) < 13:
        notas.append(f"Desvantagem: arma Pesada com {exigido} menor que 13 (p. 214).")
    if not veste.treinado_armadura and atributo != "Carisma":
        notas.append("Desvantagem: armadura sem treinamento (p. 219).")

    perto = "3 m" if "Extensão" in propriedades else "1,5 m"
    longe = ALCANCE.search(" ".join(dados["propriedades"]))
    alcance = f"{longe[1]} m" if distancia and longe else perto
    if not distancia and longe:
        alcance = f"{perto} ou {longe[1]} m"
    return Ataque(
        id=peca.item.id if peca.magico else arma.chave,
        nome=peca.nome,
        chave=peca.magico.chave if peca.magico else arma.chave,
        bonus=somar(bonus + m.ajustes("ataque")),
        dano=dado,
        bonus_dano=somar(dano + m.ajustes("dano")),
        tipo_dano=dados["tipo_dano"],
        alcance=alcance,
        propriedades=dados["propriedades"],
        maestria=dados["maestria"] if arma.chave in m.maestrias else None,
        notas=notas,
    )


def _desarmado(m: Montagem, veste: Vestimenta) -> Ataque:
    """p. 362. Vale o melhor dano entre as características que o trocam."""
    dados = ["1"]
    atributo_ataque = atributo_dano = "Força"
    if "phb:talento:valentao-de-taverna" in m.talentos:
        dados.append("1d4")
    if "phb:talento:combate-desarmado" in m.talentos:
        dados.append("1d8" if not veste.armas and not veste.escudo else "1d6")
    if _livre(veste) and "artes_marciais" in m.dados:
        dados.append(m.dados["artes_marciais"].lower())
        if m.mod("Destreza") > m.mod("Força"):
            atributo_ataque = atributo_dano = "Destreza"
    if _livre(veste) and "danca" in m.dados:
        dados.append(m.dados["danca"].lower())
        atributo_dano = "Destreza"
        if m.mod("Destreza") > m.mod("Força"):
            atributo_ataque = "Destreza"
    dado = max(dados, key=_lados)
    if dado.startswith("d"):
        dado = f"1{dado}"
    return Ataque(
        id="desarmado",
        nome="Ataque Desarmado",
        chave="phb:glossario:ataque-desarmado",
        bonus=somar(
            [
                Parcela(atributo_ataque, m.mod(atributo_ataque), phb(362)),
                Parcela("Bônus de Proficiência", m.bonus, phb(362)),
                *m.ajustes("ataque"),
            ]
        ),
        dano=dado,
        bonus_dano=somar(
            [Parcela(atributo_dano, m.mod(atributo_dano), phb(362)), *m.ajustes("dano")]
        ),
        tipo_dano="Contundente",
        alcance="1,5 m",
        propriedades=[],
        maestria=None,
        notas=[],
    )

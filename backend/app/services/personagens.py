import uuid
from dataclasses import asdict, replace
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError, ConflictError, NotFoundError
from app.models import Campanha, Historico, Personagem
from app.models.base import utc_now
from app.repositories.personagens import PersonagemRepository
from app.rules_engine import dinheiro, loja
from app.rules_engine import estado as jogo
from app.rules_engine.base import ATRIBUTOS, XP_POR_NIVEL
from app.rules_engine.catalogo import Catalogo, Registro
from app.rules_engine.equipamento import pacote_inicial
from app.rules_engine.ficha import calcular, montar
from app.rules_engine.tipos import Ajuste, Calculo, Estado, Ficha, Item, OutraClasse
from app.schemas.personagem import (
    ALVOS_DE_AJUSTE,
    Comprar,
    Descansar,
    EstadoDados,
    FichaDados,
    ItemInventario,
    MudarPV,
    OpcaoCriacao,
    OpcoesCriacao,
    PersonagemCriar,
    PersonagemDetalhe,
    PersonagemEditar,
    PersonagemExportado,
    PersonagemResumo,
    Vender,
)

# Trocar a origem ou a classe descarta as escolhas que dependiam dela. O histórico guarda.
ESCOLHAS_DEPENDENTES = {
    "classe": ("classe.", "subclasse.", "magias."),
    "subclasse": ("subclasse.", "magias.versado"),
    "especie": ("especie.",),
    "antecedente": ("antecedente.",),
}
Itens = list[ItemInventario]
MESCLADOS = {"atributos", "escolhas", "espacos_gastos", "moedas", "recursos_gastos"}


class PersonagemService:
    def __init__(self, session: Session, catalogo: Catalogo) -> None:
        self._session = session
        self._catalogo = catalogo
        self._personagens = PersonagemRepository(session)

    # Consulta

    def list(self, *, excluidos: bool = False) -> list[PersonagemResumo]:
        return [
            self._summary(personagem, campanha)
            for personagem, campanha in self._personagens.list(excluidos=excluidos)
        ]

    def get(self, personagem_id: str) -> PersonagemDetalhe:
        return self._detail(self._find(personagem_id))

    def export(self, personagem_id: str) -> PersonagemExportado:
        personagem = self._find(personagem_id)
        return PersonagemExportado(
            nome=personagem.nome,
            jogador=personagem.jogador,
            ficha=FichaDados(**personagem.ficha),
            estado=EstadoDados(**personagem.estado),
        )

    def options(self) -> OpcoesCriacao:
        classes = {item.nome: item.chave for item in self._catalogo.listar("classe")}
        return OpcoesCriacao(
            classes=[_option(item) for item in self._catalogo.listar("classe")],
            subclasses=[
                _option(item, classes.get(item.dados["classe"]))
                for item in self._catalogo.listar("subclasse")
            ],
            especies=[_option(item) for item in self._catalogo.listar("especie")],
            antecedentes=[_option(item) for item in self._catalogo.listar("antecedente")],
        )

    # Alteração

    def create(self, data: PersonagemCriar) -> PersonagemDetalhe:
        if not self._catalogo.listar("classe"):
            raise ConflictError("Importe o Livro do Jogador antes de criar personagens.")
        self._check_campaign(data.campanha_id)
        return self._add(data.nome, data.jogador, data.campanha_id, FichaDados(), EstadoDados())

    def import_file(self, data: PersonagemExportado) -> PersonagemDetalhe:
        _check_adjustments(data.ficha)
        return self._add(data.nome, data.jogador, None, data.ficha, data.estado)

    def update(self, personagem_id: str, data: PersonagemEditar) -> PersonagemDetalhe:
        personagem = self._get_active(personagem_id)
        before: dict[str, Any] = {}
        after: dict[str, Any] = {}
        sent = data.model_dump(exclude_unset=True, mode="json")
        if "campanha_id" in sent:
            self._check_campaign(sent["campanha_id"])
        for field in ("nome", "jogador", "campanha_id"):
            if field in sent and getattr(personagem, field) != sent[field]:
                before[field], after[field] = getattr(personagem, field), sent[field]
                setattr(personagem, field, sent[field])
        if "ficha" in sent:
            self._update_sheet(personagem, sent["ficha"], before, after)
        if "estado" in sent:
            state = _merge(personagem.estado, sent["estado"])
            # p. 28: o terceiro fracasso mata.
            state["morto"] = state["morto"] or state["falhas_morte"] == 3 or state["exaustao"] == 6
            if sent["estado"].get("morto") is False:
                state |= {"morto": False, "falhas_morte": 0}
                state["exaustao"] = min(state["exaustao"], 5)
            personagem.estado = _validated(EstadoDados, state)
        # O histórico cobre a ficha. Gastos de jogo, como PV e espaços, não entram.
        if after:
            self._record(personagem, "editar", before, after)
        self._session.flush()
        return self._detail(personagem)

    def change_hit_points(self, personagem_id: str, data: MudarPV) -> PersonagemDetalhe:
        personagem = self._get_active(personagem_id)
        state, sheet = self._play(personagem)
        maximum = int(sheet.pontos_vida.valor)
        if data.tipo == "dano":
            state = jogo.sofrer_dano(state, maximum, data.valor, critico=data.critico)
        elif data.tipo == "cura":
            state = jogo.curar(state, maximum, data.valor)
        else:
            state = jogo.receber_temporarios(state, data.valor)
        personagem.estado = _stored(state, maximum)
        self._session.flush()
        return self._detail(personagem)

    def rest(self, personagem_id: str, data: Descansar) -> PersonagemDetalhe:
        personagem = self._get_active(personagem_id)
        before = personagem.estado
        state, sheet = self._play(personagem)
        try:
            if data.tipo == "curto":
                state = jogo.descanso_curto(
                    state, sheet, [(item.lados, item.resultado) for item in data.dados]
                )
            else:
                state = jogo.descanso_longo(state, sheet)
        except jogo.DescansoInvalido as error:
            raise ConflictError(str(error)) from error
        personagem.estado = _stored(state, int(sheet.pontos_vida.valor))
        self._record(personagem, "descansar", before, personagem.estado)
        self._session.flush()
        return self._detail(personagem)

    def receive_equipment(self, personagem_id: str, *, refazer: bool) -> PersonagemDetalhe:
        """Coloca no inventário os pacotes escolhidos. Refazer troca só os itens iniciais."""
        personagem = self._get_active(personagem_id)
        sheet = FichaDados(**personagem.ficha)
        if sheet.equipamento_recebido and not refazer:
            raise ConflictError("O equipamento inicial já foi recebido.")
        if any(not sheet.escolhas.get(f"{origem}.equipamento") for origem in
               ("classe", "antecedente")):  # fmt: skip
            raise ConflictError("Escolha o pacote da classe e o do antecedente.")
        build = montar(_sheet(sheet), self._catalogo)
        package = pacote_inicial(build)
        if not package.itens and not package.moedas_po:
            raise ConflictError("Escolha o pacote da classe e o do antecedente.")
        items = [
            ItemInventario(
                id=uuid.uuid4().hex[:12],
                nome=item.nome,
                chave=item.chave,
                quantidade=item.quantidade,
                equipado=self._wears(build, item.chave),
                origem="inicial",
            )
            for item in package.itens
        ]
        kept = [item for item in sheet.inventario if item.origem != "inicial"]
        gold = max(0, sheet.moedas.po - sheet.moedas_iniciais_po) + package.moedas_po
        changes = {
            "inventario": [item.model_dump(mode="json") for item in items + kept],
            "moedas": {**sheet.moedas.model_dump(), "po": gold},
            "moedas_iniciais_po": package.moedas_po,
            "equipamento_recebido": True,
        }
        before = {field: personagem.ficha[field] for field in changes}
        personagem.ficha = personagem.ficha | changes
        self._record(personagem, "receber_equipamento", {"ficha": before}, {"ficha": changes})
        self._session.flush()
        return self._detail(personagem)

    def buy(self, personagem_id: str, data: Comprar) -> PersonagemDetalhe:
        personagem = self._get_active(personagem_id)
        offer = loja.abrir_oferta(data.chave, self._catalogo)
        if offer is None:
            raise NotFoundError("Este item não está à venda.")
        try:
            version = loja.achar_variante(offer, data.variante)
            base = loja.achar_base(offer, version, data.base, self._catalogo)
        except loja.OfertaInvalida as error:
            raise ConflictError(str(error)) from error
        price = loja.preco_do_lote(version, base)
        if data.preco_pc is not None:
            price = data.preco_pc
        elif price is None:
            raise ConflictError("O livro não dá preço para este item. Diga quanto ele custa.")
        else:
            price *= data.lotes
        sheet = FichaDados(**personagem.ficha)
        try:
            coins = dinheiro.pagar(sheet.moedas.model_dump(), price)
        except dinheiro.DinheiroInsuficiente as error:
            raise ConflictError(str(error)) from error
        item = ItemInventario(
            id=uuid.uuid4().hex[:12],
            nome=loja.nome_completo(offer, version, base),
            chave=offer.chave,
            quantidade=offer.lote * data.lotes,
            base=base.chave if base else None,
            variante=version.nome,
        )
        self._trade(personagem, "comprar", _stack(sheet.inventario, item), coins)
        return self._detail(personagem)

    def sell(self, personagem_id: str, data: Vender) -> PersonagemDetalhe:
        """p. 213: o equipamento é vendido pela metade do preço."""
        personagem = self._get_active(personagem_id)
        sheet = FichaDados(**personagem.ficha)
        item = next((item for item in sheet.inventario if item.id == data.item_id), None)
        if item is None:
            raise NotFoundError("Este item não está no inventário.")
        if data.quantidade > item.quantidade:
            raise ConflictError(f"O personagem só tem {item.quantidade}.")
        value = data.valor_pc
        if value is None:
            value = loja.valor_de_venda(_item(item), data.quantidade, self._catalogo)
        if value is None:
            raise ConflictError("O livro não dá preço para este item. Diga por quanto vendeu.")
        left = item.quantidade - data.quantidade
        items = [
            other.model_copy(update={"quantidade": left}) if other is item else other
            for other in sheet.inventario
            if other is not item or left
        ]
        coins = dinheiro.receber(sheet.moedas.model_dump(), value)
        self._trade(personagem, "vender", items, coins)
        return self._detail(personagem)

    def _trade(
        self, personagem: Personagem, acao: str, items: Itens, coins: dict[str, int]
    ) -> None:
        sent = {
            "inventario": [item.model_dump(mode="json") for item in items],
            "moedas": coins,
        }
        new = _validated(FichaDados, personagem.ficha | sent)
        before = {field: personagem.ficha.get(field) for field in sent}
        personagem.ficha = new
        self._record(personagem, acao, {"ficha": before}, {"ficha": sent})
        self._session.flush()

    # Bastião

    def sheet(self, personagem_id: str) -> tuple[Personagem, Calculo]:
        personagem = self._get_active(personagem_id)
        return personagem, self._play(personagem)[1]

    def move_coins(self, personagem_id: str, delta_pc: int) -> None:
        """Entrada ou saída de dinheiro que não vem da loja."""
        if not delta_pc:
            return
        personagem = self._get_active(personagem_id)
        sheet = FichaDados(**personagem.ficha)
        coins = sheet.moedas.model_dump()
        try:
            coins = (
                dinheiro.receber(coins, delta_pc)
                if delta_pc > 0
                else dinheiro.pagar(coins, -delta_pc)
            )
        except dinheiro.DinheiroInsuficiente as error:
            raise ConflictError(str(error)) from error
        self._trade(personagem, "receber" if delta_pc > 0 else "pagar", sheet.inventario, coins)

    def receive_item(self, personagem_id: str, item: ItemInventario) -> PersonagemDetalhe:
        personagem = self._get_active(personagem_id)
        sheet = FichaDados(**personagem.ficha)
        coins = sheet.moedas.model_dump()
        self._trade(personagem, "receber", _stack(sheet.inventario, item), coins)
        return self._detail(personagem)

    # Combate

    def play(self, personagem_id: str) -> tuple[str, Estado, Calculo] | None:
        """Nome, estado e números de quem está em jogo. Vazio se saiu ou foi para a lixeira."""
        personagem = self._personagens.get(personagem_id)
        if personagem is None or personagem.excluido_em is not None:
            return None
        return personagem.nome, *self._play(personagem)

    def store_play(self, personagem_id: str, changes: dict[str, Any]) -> None:
        """Grava na ficha o que aconteceu com o personagem no combate."""
        personagem = self._personagens.get(personagem_id)
        if personagem is None or personagem.excluido_em is not None:
            return
        state, sheet = self._play(personagem)
        personagem.estado = _stored(replace(state, **changes), int(sheet.pontos_vida.valor))
        self._session.flush()

    def delete(self, personagem_id: str) -> PersonagemDetalhe:
        """Move para a lixeira. Nada é apagado do banco."""
        personagem = self._get_active(personagem_id)
        personagem.excluido_em = utc_now()
        self._record(personagem, "excluir", {}, {})
        self._session.flush()
        return self._detail(personagem)

    def restore(self, personagem_id: str) -> PersonagemDetalhe:
        personagem = self._find(personagem_id)
        if personagem.excluido_em is None:
            raise ConflictError("Este personagem não está na lixeira.")
        personagem.excluido_em = None
        self._record(personagem, "restaurar", {}, {})
        self._session.flush()
        return self._detail(personagem)

    # Apoio

    def _find(self, personagem_id: str) -> Personagem:
        personagem = self._personagens.get(personagem_id)
        if personagem is None:
            raise NotFoundError("Personagem não encontrado.")
        return personagem

    def _get_active(self, personagem_id: str) -> Personagem:
        personagem = self._find(personagem_id)
        if personagem.excluido_em is not None:
            raise ConflictError("Este personagem está na lixeira. Restaure-o antes de alterar.")
        return personagem

    def _check_campaign(self, campanha_id: str | None) -> None:
        if campanha_id is None:
            return
        campanha = self._session.get(Campanha, campanha_id)
        if campanha is None or campanha.excluido_em is not None:
            raise NotFoundError("Campanha não encontrada.")

    def _add(
        self,
        nome: str,
        jogador: str,
        campanha_id: str | None,
        ficha: FichaDados,
        estado: EstadoDados,
    ) -> PersonagemDetalhe:
        personagem = self._personagens.add(
            Personagem(
                nome=nome,
                jogador=jogador,
                campanha_id=campanha_id,
                ficha=ficha.model_dump(mode="json"),
                estado=estado.model_dump(mode="json"),
            )
        )
        self._record(personagem, "criar", {}, {"nome": nome, "ficha": personagem.ficha})
        return self._detail(personagem)

    def _update_sheet(
        self,
        personagem: Personagem,
        sent: dict[str, Any],
        before: dict[str, Any],
        after: dict[str, Any],
    ) -> None:
        # Completa os campos que não existiam quando a ficha foi gravada.
        old = FichaDados(**personagem.ficha).model_dump(mode="json")
        new = _merge(old, sent)
        if "outras_classes" not in sent:
            # A classe que virou a inicial deixa de ser uma das outras.
            new["outras_classes"] = [
                item for item in new["outras_classes"] if item["classe"] != new["classe"]
            ]
        if new["classe"] != old["classe"] and "subclasse" not in sent:
            new["subclasse"] = None
        for field, prefixes in ESCOLHAS_DEPENDENTES.items():
            if new[field] != old[field]:
                new["escolhas"] = {
                    slot: values
                    for slot, values in new["escolhas"].items()
                    if not slot.startswith(prefixes) or slot in sent.get("escolhas", {})
                }
        _drop_other_class_choices(old, new)
        _drop_moved_hit_dice(old, new)
        if new["nivel"] != old["nivel"]:
            # O XP acompanha o nível para cima, nunca para baixo do que o nível exige.
            new["xp"] = max(new["xp"], XP_POR_NIVEL[new["nivel"] - 1])
        new = _validated(FichaDados, new)
        _check_adjustments(FichaDados(**new))
        changed = [field for field in new if new[field] != old[field]]
        if not changed:
            return
        before["ficha"] = {field: old[field] for field in changed}
        after["ficha"] = {field: new[field] for field in changed}
        personagem.ficha = new

    def _wears(self, build, chave: str | None) -> bool:
        """Veste a armadura e o escudo que a pessoa sabe usar. As armas ficam guardadas."""
        registro = self._catalogo.abrir(chave, "equipamento")
        if registro is None:
            return False
        tipo = registro.dados["tipo"]
        treinos = {item.nome for item in build.armaduras}
        if tipo == "Escudo" or tipo.startswith("Armadura"):
            return tipo.split(" ")[-1] in treinos
        return False

    def _play(self, personagem: Personagem) -> tuple[Estado, Calculo]:
        state = Estado(**EstadoDados(**personagem.estado).model_dump())
        sheet = calcular(
            _sheet(FichaDados(**personagem.ficha)), self._catalogo, exaustao=state.exaustao
        )
        return jogo.ajustar(state, sheet), sheet

    def _detail(self, personagem: Personagem) -> PersonagemDetalhe:
        state, sheet = self._play(personagem)
        return PersonagemDetalhe(
            id=personagem.id,
            nome=personagem.nome,
            jogador=personagem.jogador,
            campanha_id=personagem.campanha_id,
            ficha=FichaDados(**personagem.ficha),
            estado=EstadoDados(**asdict(state)),
            calculo=sheet,
            criado_em=personagem.criado_em,
            atualizado_em=personagem.atualizado_em,
            excluido_em=personagem.excluido_em,
        )

    def _summary(self, personagem: Personagem, campanha: str | None) -> PersonagemResumo:
        state, sheet = self._play(personagem)
        return PersonagemResumo(
            id=personagem.id,
            nome=personagem.nome,
            jogador=personagem.jogador,
            campanha_id=personagem.campanha_id,
            campanha=campanha,
            nivel=sheet.nivel,
            classes=sheet.classes,
            especie=sheet.especie,
            pv_atual=state.pv_atual or 0,
            pv_maximo=int(sheet.pontos_vida.valor),
            classe_armadura=int(sheet.classe_armadura.valor),
            pendencias=len(sheet.pendencias),
            atualizado_em=personagem.atualizado_em,
            excluido_em=personagem.excluido_em,
        )

    def _record(
        self, personagem: Personagem, acao: str, antes: dict[str, Any], depois: dict[str, Any]
    ) -> None:
        self._session.add(
            Historico(
                entidade="personagem",
                entidade_id=personagem.id,
                acao=acao,
                antes=antes,
                depois=depois,
            )
        )


def _stored(state: Estado, maximum: int) -> dict:
    """PV cheio fica vazio no banco, para continuar cheio quando o máximo mudar."""
    full = state.pv_atual is not None and state.pv_atual >= maximum
    return asdict(replace(state, pv_atual=None) if full else state)


def _sheet(data: FichaDados) -> Ficha:
    return Ficha(
        nivel=data.nivel,
        classe=data.classe,
        subclasse=data.subclasse,
        outras_classes=[OutraClasse(**item.model_dump()) for item in data.outras_classes],
        especie=data.especie,
        antecedente=data.antecedente,
        metodo_atributos=data.metodo_atributos,
        atributos={nome: data.atributos.get(nome) for nome in ATRIBUTOS},
        rolagens=data.rolagens,
        escolhas=data.escolhas,
        pv_rolados=data.pv_rolados,
        inventario=[_item(item) for item in data.inventario],
        ajustes=[Ajuste(item.alvo, item.valor, item.motivo) for item in data.ajustes],
        equipamento_recebido=data.equipamento_recebido,
    )


def _item(data: ItemInventario) -> Item:
    return Item(**data.model_dump(exclude={"origem", "notas"}))


def _stack(items: list[ItemInventario], new: ItemInventario) -> list[ItemInventario]:
    """Junta com um igual. Quem está em uso ou tem anotação própria fica como está."""
    for index, item in enumerate(items):
        same = all(getattr(item, field) == getattr(new, field) for field in
                   ("nome", "chave", "base", "variante", "origem", "notas"))  # fmt: skip
        if same and not item.sintonizado and not item.equipado:
            merged = item.model_copy(update={"quantidade": item.quantidade + new.quantidade})
            return [*items[:index], merged, *items[index + 1 :]]
    return [*items, new]


def _merge(old: dict[str, Any], sent: dict[str, Any]) -> dict[str, Any]:
    new = old | sent
    for field in MESCLADOS & sent.keys():
        new[field] = {key: value for key, value in (old[field] | sent[field]).items() if value}
    return new


def _drop_other_class_choices(old: dict[str, Any], new: dict[str, Any]) -> None:
    """Sair de uma classe, ou trocar a subclasse dela, descarta as escolhas que dependiam disso."""
    current = {item["classe"]: item for item in new["outras_classes"]}
    for item in old["outras_classes"]:
        prefix = f"{item['classe'].rsplit(':', 1)[1]}/"
        after = current.get(item["classe"])
        if after is None:
            gone = (prefix,)
        elif after["subclasse"] != item["subclasse"]:
            gone = tuple(f"{prefix}{part}" for part in ESCOLHAS_DEPENDENTES["subclasse"])
        else:
            continue
        new["escolhas"] = {
            slot: values for slot, values in new["escolhas"].items() if not slot.startswith(gone)
        }


def _drop_moved_hit_dice(old: dict[str, Any], new: dict[str, Any]) -> None:
    """Um resultado jogado vale para o dado da classe daquele nível."""

    def owner(sheet: dict[str, Any], level: str) -> str | None:
        return next(
            (i["classe"] for i in sheet["outras_classes"] if int(level) in i["niveis"]),
            sheet["classe"],
        )

    new["pv_rolados"] = {
        level: value
        for level, value in new["pv_rolados"].items()
        if level not in old["pv_rolados"]
        or value != old["pv_rolados"][level]
        or owner(old, level) == owner(new, level)
    }


def _validated(model: type[BaseModel], data: dict[str, Any]) -> dict[str, Any]:
    try:
        return model(**data).model_dump(mode="json")
    except ValidationError as error:
        raise AppError("A ficha recebeu um valor fora do permitido.") from error


def _check_adjustments(data: FichaDados) -> None:
    unknown = [item.alvo for item in data.ajustes if item.alvo not in ALVOS_DE_AJUSTE]
    if unknown:
        raise AppError(f"Ajuste desconhecido: {unknown[0]}.")


def _option(record: Registro, classe: str | None = None) -> OpcaoCriacao:
    data = record.dados
    if record.categoria == "classe":
        summary = {
            "Atributo primário": data["atributo_primario"],
            "Dado de Vida": f"d{data['dado_vida']}",
            "Salvaguardas": " e ".join(data["salvaguardas"]),
            "Armaduras": data["armaduras"],
        }
    elif record.categoria == "subclasse":
        summary = {"Lema": data["lema"].strip("*")}
    elif record.categoria == "especie":
        summary = {
            "Tamanho": data["tamanho"].split(" (")[0]
            + (" ou Pequeno" if " ou Pequeno" in data["tamanho"] else ""),
            "Deslocamento": data["deslocamento"],
            "Traços": ", ".join(item["nome"] for item in data["tracos"]),
        }
    else:
        summary = {
            "Atributos": ", ".join(data["atributos"]),
            "Talento": data["talento"],
            "Perícias": " e ".join(data["pericias"]),
            "Ferramentas": _without_reference(data["ferramentas"]),
        }
    return OpcaoCriacao(
        chave=record.chave,
        nome=record.nome,
        pagina=record.ref.pagina,
        resumo=summary,
        classe=classe,
        rejeitado=record.rejeitado,
    )


def _without_reference(text: str) -> str:
    """Tira a remissão ao capítulo: "Escolha um tipo de ... (veja o capítulo 6)"."""
    return text.split(" (veja")[0]

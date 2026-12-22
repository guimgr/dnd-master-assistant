import pytest

from tests.regras_ficticias import montar_catalogo

URL = "/api/personagens"
CRIACAO = {
    "classe": "phb:classe:barbaro",
    "especie": "phb:especie:anao",
    "antecedente": "phb:antecedente:padeiro",
    "atributos": {
        "Força": 15, "Destreza": 14, "Constituição": 13,
        "Inteligência": 12, "Sabedoria": 10, "Carisma": 8,
    },
    "escolhas": {
        "antecedente.atributos": ["Força+2,Constituição+1"],
        "antecedente.equipamento": ["A"],
        "classe.equipamento": ["A"],
        "classe.pericias": ["Atletismo", "Religião"],
        "idiomas": ["Orc", "Goblin"],
    },
}  # fmt: skip


class CatalogoFixo:
    def load(self, _session):
        return montar_catalogo()


@pytest.fixture
def api(client):
    client.app.state.catalogo = CatalogoFixo()
    return client


@pytest.fixture
def pessoa(api):
    criado = api.post(URL, json={"nome": " Broa "}).json()
    return editar(api, criado["id"], ficha=CRIACAO)


def editar(api, id, **mudancas):
    resposta = api.patch(f"{URL}/{id}", json=mudancas)
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def test_books_are_required(client):
    resposta = client.post(URL, json={"nome": "Broa"})
    assert resposta.status_code == 409
    assert "Livro do Jogador" in resposta.json()["detail"]


def test_create_edit_and_list(api, pessoa):
    assert pessoa["nome"] == "Broa"
    assert pessoa["calculo"]["pontos_vida"]["valor"] == 12 + 2 + 1 + 2
    assert [p["etapa"] for p in pessoa["calculo"]["pendencias"]] == ["equipamento"]
    (resumo,) = api.get(URL).json()
    (classe,) = resumo["classes"]
    assert (classe["nome"], resumo["nivel"], resumo["pv_maximo"]) == ("Bárbaro", 1, 17)


def test_partial_edits_do_not_erase_other_choices(api, pessoa):
    depois = editar(api, pessoa["id"], ficha={"escolhas": {"idiomas": ["Anão"]}})
    assert depois["ficha"]["escolhas"]["classe.pericias"] == ["Atletismo", "Religião"]
    assert depois["ficha"]["escolhas"]["idiomas"] == ["Anão"]
    depois = editar(api, pessoa["id"], ficha={"moedas": {"po": 5}})
    assert editar(api, pessoa["id"], ficha={"moedas": {"pp": 2}})["ficha"]["moedas"]["po"] == 5


def test_changing_class_drops_only_its_choices(api, pessoa):
    depois = editar(api, pessoa["id"], ficha={"classe": "phb:classe:mago"})
    escolhas = depois["ficha"]["escolhas"]
    assert "classe.pericias" not in escolhas
    assert "antecedente.atributos" in escolhas


def test_level_up_raises_experience_to_the_minimum(api, pessoa):
    assert editar(api, pessoa["id"], ficha={"nivel": 5})["ficha"]["xp"] == 6500
    assert editar(api, pessoa["id"], ficha={"xp": 7000})["ficha"]["nivel"] == 5
    assert editar(api, pessoa["id"], ficha={"nivel": 4})["ficha"]["xp"] == 7000


def test_starting_equipment_can_be_redone(api, pessoa):
    url = f"{URL}/{pessoa['id']}/equipamento-inicial"
    primeira = api.post(url, json={}).json()
    assert primeira["ficha"]["moedas"]["po"] == 13
    assert primeira["calculo"]["pendencias"] == []
    # O Bárbaro sabe usar armadura Média, então o Peitoral já vem vestido.
    assert primeira["calculo"]["classe_armadura"]["valor"] == 16
    assert api.post(url, json={}).status_code == 409

    comprado = {"id": "x", "nome": "Vaca", "quantidade": 1}
    editar(api, pessoa["id"], ficha={
        "inventario": [*primeira["ficha"]["inventario"], comprado], "moedas": {"po": 20},
        "escolhas": {"classe.equipamento": ["B"]},
    })  # fmt: skip
    refeita = api.post(url, json={"refazer": True}).json()
    nomes = [item["nome"] for item in refeita["ficha"]["inventario"]]
    assert nomes == ["Pá de Forno", "Farinha", "Vaca"]
    assert refeita["ficha"]["moedas"]["po"] == 7 + 60 + 8


def test_hit_points_and_rests(api, pessoa):
    url = f"{URL}/{pessoa['id']}"
    assert pessoa["estado"]["pv_atual"] == 17
    ferido = api.post(f"{url}/pv", json={"tipo": "dano", "valor": 10}).json()
    assert ferido["estado"]["pv_atual"] == 7
    editar(api, pessoa["id"], estado={"recursos_gastos": {"Fúria": 2}, "exaustao": 1})
    corpo = {"tipo": "curto", "dados": [{"lados": 12, "resultado": 3}]}
    curto = api.post(f"{url}/descanso", json=corpo).json()
    assert curto["estado"]["pv_atual"] == 7 + 3 + 2
    assert curto["estado"]["recursos_gastos"] == {"Fúria": 1}
    assert api.post(f"{url}/descanso", json=corpo).status_code == 409
    longo = api.post(f"{url}/descanso", json={"tipo": "longo"}).json()
    assert longo["estado"]["pv_atual"] == 17
    assert longo["estado"]["exaustao"] == 0


def test_full_hit_points_follow_the_maximum(api, pessoa):
    url = f"{URL}/{pessoa['id']}"
    api.post(f"{url}/pv", json={"tipo": "dano", "valor": 5})
    ferido = editar(api, pessoa["id"], ficha={"nivel": 2})
    assert ferido["estado"]["pv_atual"] == 12
    api.post(f"{url}/pv", json={"tipo": "cura", "valor": 99})
    cheio = editar(api, pessoa["id"], ficha={"nivel": 3})
    assert cheio["estado"]["pv_atual"] == cheio["calculo"]["pontos_vida"]["valor"]


def test_third_failure_kills_and_can_be_undone(api, pessoa):
    morto = editar(api, pessoa["id"], estado={"pv_atual": 0, "falhas_morte": 3})
    assert morto["estado"]["morto"]
    vivo = editar(api, pessoa["id"], estado={"morto": False, "pv_atual": 1})
    assert (vivo["estado"]["morto"], vivo["estado"]["falhas_morte"]) == (False, 0)


def test_export_and_import(api, pessoa):
    arquivo = api.get(f"{URL}/{pessoa['id']}/exportar").json()
    copia = api.post(f"{URL}/importar", json=arquivo).json()
    assert copia["id"] != pessoa["id"]
    assert copia["ficha"] == pessoa["ficha"]
    assert api.post(f"{URL}/importar", json={**arquivo, "formato": "outro"}).status_code == 422


def test_trash_and_restore(api, pessoa):
    url = f"{URL}/{pessoa['id']}"
    api.delete(url)
    assert api.get(URL).json() == []
    assert [p["nome"] for p in api.get(URL, params={"excluidos": True}).json()] == ["Broa"]
    assert api.patch(url, json={"nome": "Outra"}).status_code == 409
    assert api.post(f"{url}/restaurar").json()["excluido_em"] is None
    assert api.post(f"{url}/restaurar").status_code == 409


@pytest.mark.parametrize(
    "corpo",
    [
        {"ficha": {"nivel": 21}},
        {"ficha": {"atributos": {"Sorte": 10}}},
        {"ficha": {"inventada": 1}},
        {"estado": {"exaustao": 7}},
        {"nome": "  "},
    ],
)
def test_invalid_values_are_refused(api, pessoa, corpo):
    assert api.patch(f"{URL}/{pessoa['id']}", json=corpo).status_code == 422


def test_unknown_adjustment_and_campaign(api, pessoa):
    ajuste = {"ficha": {"ajustes": [{"alvo": "sorte", "valor": 1}]}}
    assert api.patch(f"{URL}/{pessoa['id']}", json=ajuste).status_code == 400
    assert api.patch(f"{URL}/{pessoa['id']}", json={"campanha_id": "nada"}).status_code == 404


def test_campaign_name_in_the_list(api, pessoa):
    campanha = api.post("/api/campanhas", json={"nome": "Forno"}).json()
    editar(api, pessoa["id"], campanha_id=campanha["id"])
    assert api.get(URL).json()[0]["campanha"] == "Forno"
    api.delete(f"/api/campanhas/{campanha['id']}")
    assert api.get(URL).json()[0]["campanha"] is None


def test_creation_options_and_full_lists(api):
    opcoes = api.get(f"{URL}/opcoes").json()
    assert [c["nome"] for c in opcoes["classes"]] == ["Bárbaro", "Mago", "Monge"]
    assert opcoes["subclasses"][0]["classe"] == "phb:classe:barbaro"
    magias = api.get("/api/biblioteca/magias").json()
    assert next(m for m in magias if m["nome"] == "Faisca")["componentes"] == "V"
    itens = api.get("/api/biblioteca/equipamentos").json()
    assert next(i for i in itens if i["nome"] == "Chapa")["desvantagem_furtividade"]


MAGO = {"classe": "phb:classe:mago", "subclasse": None, "niveis": [2]}


def test_multiclass_choices_follow_the_class(api, pessoa):
    ficha = {
        "nivel": 3,
        "outras_classes": [MAGO],
        "pv_rolados": {"2": 5, "3": 9},
        "escolhas": {"mago/magias.truques": ["phb:magia:faisca"]},
    }
    depois = editar(api, pessoa["id"], ficha=ficha)
    assert [i["nivel"] for i in depois["calculo"]["classes"]] == [2, 1]
    assert depois["ficha"]["pv_rolados"] == {"2": 5, "3": 9}
    # Trocar a posse do nível descarta só o dado daquele nível.
    trocado = editar(api, pessoa["id"], ficha={"outras_classes": [MAGO | {"niveis": [2, 3]}]})
    assert trocado["ficha"]["pv_rolados"] == {"2": 5}
    assert "mago/magias.truques" in trocado["ficha"]["escolhas"]
    sem = editar(api, pessoa["id"], ficha={"outras_classes": []})
    assert "mago/magias.truques" not in sem["ficha"]["escolhas"]
    assert sem["ficha"]["escolhas"]["classe.pericias"] == ["Atletismo", "Religião"]


def test_other_class_can_become_the_first(api, pessoa):
    editar(api, pessoa["id"], ficha={"nivel": 2, "outras_classes": [MAGO]})
    depois = editar(api, pessoa["id"], ficha={"classe": "phb:classe:mago"})
    assert depois["ficha"]["outras_classes"] == []


@pytest.mark.parametrize(
    "outras",
    [
        [MAGO | {"classe": "phb:classe:barbaro"}],
        [MAGO, MAGO | {"niveis": [3]}],
        [MAGO, {"classe": "phb:classe:monge", "niveis": [2]}],
        [MAGO | {"niveis": [1]}],
        [MAGO | {"niveis": []}],
    ],
)
def test_invalid_multiclass_is_refused(api, pessoa, outras):
    corpo = {"ficha": {"nivel": 3, "outras_classes": outras}}
    assert api.patch(f"{URL}/{pessoa['id']}", json=corpo).status_code in (400, 422)


def test_sheet_exported_before_multiclass_still_opens(api, pessoa):
    arquivo = api.get(f"{URL}/{pessoa['id']}/exportar").json()
    del arquivo["ficha"]["outras_classes"]
    arquivo["estado"]["dados_vida_gastos"] = 1
    importado = api.post(f"{URL}/importar", json=arquivo).json()
    assert importado["estado"]["dados_vida_gastos"] == {"12": 1}

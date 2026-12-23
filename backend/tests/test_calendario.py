import pytest

from app.rules_engine import calendario as regras
from app.rules_engine.calendario import Data, Lua, Marco


def dia(calendario, ano, periodo, numero):
    return regras.para_dia(calendario, Data(ano, periodo, numero))


# Livro do Mestre, p. 145 e 146


def test_greyhawk_year_has_the_shape_of_the_book():
    greyhawk = regras.greyhawk()
    meses = [p for p in greyhawk.periodos if not p.festival]
    festivais = [p for p in greyhawk.periodos if p.festival]
    assert regras.dias_do_ano(greyhawk) == 360
    assert (len(meses), {p.dias for p in meses}) == (12, {28})
    assert (len(festivais), {p.dias for p in festivais}) == (4, {6})
    assert greyhawk.periodos[0].nome == "Festival da Escassez"
    assert len(greyhawk.semana) == 7


def test_every_greyhawk_month_starts_the_week_and_festivals_have_no_weekday():
    greyhawk = regras.greyhawk()
    for ano in (0, 1, 576):
        for index, periodo in enumerate(greyhawk.periodos):
            esperado = None if periodo.festival else 0
            assert regras.dia_da_semana(greyhawk, dia(greyhawk, ano, index, 1)) == esperado


def test_blue_moon_is_full_during_the_four_festivals():
    greyhawk = regras.greyhawk()
    celene = greyhawk.luas[1]
    for index, periodo in enumerate(greyhawk.periodos):
        cheias = {
            regras.fase(celene, dia(greyhawk, 576, index, n)) == "Cheia"
            for n in range(1, periodo.dias + 1)
        }
        assert cheias == {True} if periodo.festival else False in cheias


def test_seasons_change_in_the_middle_of_a_month():
    greyhawk = regras.greyhawk()
    vistas = [
        regras.estacao(greyhawk, dia(greyhawk, 3, *data))
        for data in ((0, 1), (2, 14), (2, 15), (6, 15), (10, 15), (14, 15), (15, 28))
    ]
    assert vistas == [
        "Inverno", "Inverno", "Primavera", "Verão", "Outono", "Inverno", "Inverno",
    ]  # fmt: skip


# Contas


@pytest.mark.parametrize("modelo", regras.MODELOS)
def test_date_and_day_agree(modelo):
    calendario = regras.MODELOS[modelo]()
    tamanho = regras.dias_do_ano(calendario)
    for numero in (*range(tamanho * 2), 99_999 * tamanho + 100):
        assert regras.para_dia(calendario, regras.para_data(calendario, numero)) == numero


def test_moon_goes_through_the_eight_phases():
    lua = Lua("Prata", 8, cheia=100)
    assert [regras.fase(lua, 100 + n) for n in range(9)] == [*regras.FASES, "Cheia"]
    assert regras.fase(lua, 0) == regras.FASES[4]
    assert regras.fase(Lua("Prata", 8), 100) is None


def test_marks_repeat():
    comum = regras.comum()
    unico, anual, dezena = (
        Marco("a", "A", 10), Marco("b", "B", 10, repete="ano"),
        Marco("c", "C", 10, repete="dias", a_cada=10),
    )  # fmt: skip
    assert regras.ocorrencias(comum, unico, 0, 1_000) == [10]
    assert regras.ocorrencias(comum, anual, 11, 800) == [375, 740]
    assert regras.ocorrencias(comum, dezena, 15, 40) == [20, 30, 40]
    assert regras.ocorrencias(comum, dezena, 0, 9) == []


def test_changing_the_months_keeps_the_dates():
    antes, depois = regras.comum(), regras.comum()
    antes.hoje = depois.hoje = dia(antes, 2, 2, 31)
    depois.marcos = [Marco("a", "A", dia(antes, 5, 11, 25))]
    depois.periodos[2].dias = 20
    regras.trocar_estrutura(antes, depois)
    assert regras.para_data(depois, depois.hoje) == Data(2, 2, 20)
    assert regras.para_data(depois, depois.marcos[0].dia) == Data(5, 11, 25)


# API


@pytest.fixture
def campanha(client):
    criada = client.post("/api/campanhas", json={"nome": "Lagoa"}).json()
    return criada["id"]


@pytest.fixture
def rota(client, campanha):
    rota = f"/api/campanhas/{campanha}/calendario"
    assert client.get(rota).json() is None
    assert client.post(rota, json={"modelo": "comum", "ano": 10}).status_code == 201
    return rota


def marco(titulo, numero, **dados):
    return {"titulo": titulo, "data": {"ano": 10, "periodo": 0, "numero": numero}, **dados}


def test_time_passes_and_tells_what_happened(client, rota):
    client.post(f"{rota}/marcos", json=marco("Feira", 5, repete="dias", a_cada=7, duracao=2))
    client.post(f"{rota}/marcos", json=marco("Cerco", 9))
    client.post(f"{rota}/marcos", json=marco("Coroação", 30))
    visto = client.post(f"{rota}/avancar", json={"dias": 12, "motivo": "Viagem"}).json()
    assert visto["hoje"]["texto"] == "13 de Janeiro, ano 10"
    assert [(o["titulo"], o["faltam"]) for o in visto["aconteceu"]] == [
        ("Feira", -8), ("Cerco", -4), ("Feira", -1),
    ]  # fmt: skip
    # A feira do dia 12 ainda dura; o cerco ficou para trás.
    assert [(o["titulo"], o["faltam"]) for o in visto["proximos"]] == [
        ("Feira", -1), ("Coroação", 17),
    ]  # fmt: skip
    assert visto["registro"] == [
        {"texto": "13 de Janeiro, ano 10", "dias": 12, "motivo": "Viagem"}
    ]
    dias = {d["numero"]: d["marcos"] for d in visto["mes"]["dias"] if d["marcos"]}
    assert dias[5] == dias[6] == ["Feira"]
    assert (dias[9], dias[30]) == (["Cerco"], ["Coroação"])

    volta = client.post(f"{rota}/avancar", json={"dias": -12}).json()
    assert (volta["hoje"]["data"]["numero"], volta["aconteceu"]) == (1, [])
    for errado in (0, -9_999):
        assert client.post(f"{rota}/avancar", json={"dias": errado}).status_code == 422


def test_structure_belongs_to_the_table(client, rota):
    client.post(f"{rota}/marcos", json=marco("Baile", 25))
    estrutura = {
        "nome": "Roda da Lagoa",
        "periodos": [{"nome": "Junco", "dias": 20}, {"nome": "Lodo", "dias": 3, "festival": True}],
        "semana": ["Pato", "Ganso"],
        "estacoes": [{"nome": "Cheia", "periodo": 1, "dia": 9}],
        "luas": [
            {"nome": "Ovo", "ciclo": 5, "cheia": {"ano": 10, "periodo": 0, "numero": 3}},
            {"nome": "Casca", "ciclo": 9},
        ],
    }
    visto = client.put(f"{rota}/estrutura", json=estrutura).json()
    assert visto["calendario"]["origem"] == "proprio"
    assert visto["marcos"][0]["texto"] == "20 de Junco, ano 10"
    assert visto["calendario"]["estacoes"][0]["dia"] == 3
    assert [lua["fase"] for lua in visto["hoje"]["luas"]] == ["Crescente", None]
    assert [(d["numero"], d["luas"][0]["fase"]) for d in visto["mes"]["dias"] if d["luas"]][:2] == [
        (3, "Cheia"), (5, "Nova"),
    ]  # fmt: skip
    festival = client.get(rota, params={"ano": 10, "periodo": 1}).json()["mes"]
    assert (festival["nome"], festival["comeca_em"]) == ("Lodo", None)
    for errado in (
        {**estrutura, "periodos": []},
        {**estrutura, "periodos": [{"nome": "Lodo", "dias": 3, "festival": True}]},
        {**estrutura, "estacoes": [{"nome": "X", "periodo": 2}]},
    ):
        assert client.put(f"{rota}/estrutura", json=errado).status_code == 422


def test_telling_the_full_moon_keeps_the_book_calendar(client, campanha):
    rota = f"/api/campanhas/{campanha}/calendario"
    modelo = client.post(rota, json={"modelo": "greyhawk"}).json()["calendario"]
    estrutura = {k: modelo[k] for k in ("nome", "periodos", "semana", "estacoes")}
    estrutura["luas"] = [
        {"nome": lua["nome"], "ciclo": lua["ciclo"], "cheia": {"ano": 1, "periodo": 1, "numero": 9}}
        for lua in modelo["luas"]
    ]
    visto = client.put(f"{rota}/estrutura", json=estrutura).json()
    assert (visto["calendario"]["origem"], visto["ref"]["pagina"]) == ("greyhawk", 146)
    estrutura["semana"] = estrutura["semana"][1:]
    visto = client.put(f"{rota}/estrutura", json=estrutura).json()
    assert visto["calendario"]["origem"] == "proprio"


def test_marks_are_checked(client, campanha, rota):
    assert client.post(f"{rota}/marcos", json=marco("X", 32)).status_code == 422
    assert client.post(f"{rota}/marcos", json=marco("X", 1, repete="dias")).status_code == 422
    alheio = marco("X", 1, entidade_id="outra")
    assert client.post(f"{rota}/marcos", json=alheio).status_code == 422
    assert client.post(rota, json={"modelo": "comum"}).status_code == 409

    evento = {"campanha_id": campanha, "tipo": "evento", "nome": "Queda da ponte"}
    evento_id = client.post("/api/entidades", json=evento).json()["id"]
    visto = client.post(f"{rota}/marcos", json=marco("Ponte", 3, entidade_id=evento_id)).json()
    (guardado,) = visto["marcos"]
    assert guardado["entidade"] == "Queda da ponte"
    marco_id = guardado["marco"]["id"]
    visto = client.put(f"{rota}/marcos/{marco_id}", json=marco("Ponte nova", 4)).json()
    assert [(m["marco"]["titulo"], m["data"]["numero"]) for m in visto["marcos"]] == [
        ("Ponte nova", 4)
    ]
    assert client.delete(f"{rota}/marcos/{marco_id}").json()["marcos"] == []
    assert client.delete(f"{rota}/marcos/{marco_id}").status_code == 404


def test_players_only_see_what_was_shown(client, campanha, rota):
    visao = f"/api/campanhas/{campanha}/jogadores"
    client.post(f"{rota}/marcos", json=marco("Traição", 8, notas="O duque"))
    assert client.get(visao).json()["calendario"] is None
    client.post(f"{rota}/marcos", json=marco("Baile", 5, notas="Veneno", visivel=True))
    visto = client.get(visao)
    assert visto.json()["calendario"] == {
        "hoje": None, "estacao": None, "marcos": ["Baile: 5 de Janeiro, ano 10"],
    }  # fmt: skip
    client.patch(rota, json={"visivel": True, "hoje": {"ano": 10, "periodo": 1, "numero": 2}})
    visto = client.get(visao)
    assert visto.json()["calendario"]["hoje"] == "2 de Fevereiro, ano 10"
    for segredo in ("Traição", "duque", "Veneno"):
        assert segredo not in visto.text

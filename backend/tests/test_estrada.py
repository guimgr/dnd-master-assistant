"""Viagens, perseguições e armadilhas. A conferência com o livro está em test_motor_com_livro.py."""

from itertools import cycle

import pytest
from sqlalchemy.orm import Session

from app.models import Personagem
from app.rules_engine import perseguicao, viagem
from app.rules_engine.perseguicao import (
    AcaoInvalida,
    Corredor,
    Fuga,
    Perseguicao,
    Turno,
    da_vez,
    jogar_turno,
    lider,
    tentar_fuga,
)
from app.rules_engine.viagem import Clima, Estagio, Viagem, Viajante, andar
from app.schemas.personagem import EstadoDados, FichaDados


def dado(*valores):
    fila = cycle(valores)
    return lambda lados: next(fila)


def estagio(**campos):
    return Estagio("e1", **{"distancia_km": 72, **campos})


# Viagem


@pytest.mark.parametrize(
    ("campos", "ritmo", "dias"),
    [
        ({"terreno": "Pradaria", "ritmo": "Rápido"}, "Rápido", 1.6),
        ({"terreno": "Floresta", "ritmo": "Rápido"}, "Normal", 2),
        # Estrada boa sobe um passo; companheiro lento segura o grupo.
        ({"terreno": "Montanha", "ritmo": "Normal", "estrada_boa": True}, "Normal", 2),
        ({"terreno": "Pradaria", "viajante_lento": True}, "Lento", 2.67),
        ({"terreno": "Ártico", "ritmo": "Rápido"}, "Normal", 2),
        ({"terreno": "Ártico", "ritmo": "Rápido", "equipamento_artico": True}, "Rápido", 1.6),
        # Voando a 18 m: 9 km/h, 72 km por dia, e o terreno não importa.
        ({"terreno": "Montanha", "movimento": "especial", "deslocamento": 18}, "Normal", 1),
        ({"terreno": "Aquático", "movimento": "veiculo", "km_h": 3, "horas_por_dia": 24}, None, 1),
    ],
)
def test_terrain_limits_the_pace(campos, ritmo, dias):
    andamento = andar(estagio(**campos))
    assert (andamento.ritmo, andamento.dias) == (ritmo, dias)


def test_special_movement_rounds_down():
    voo = estagio(movimento="especial", deslocamento=15, ritmo="Rápido")
    assert andar(voo).km_por_dia == 80
    voo.deslocamento = 9
    assert andar(voo).km_por_dia == 48
    voo.ritmo, voo.deslocamento = "Lento", 10
    assert andar(voo).km_por_dia == 26


def test_long_days_ask_for_saves_and_altitude_doubles_the_hours():
    assert andar(estagio()).cds_prolongada == []
    assert andar(estagio(horas_por_dia=10)).cds_prolongada == [11, 12]
    # Seis horas contam como doze.
    assert andar(estagio(horas_por_dia=6, altitude_elevada=True)).cds_prolongada == [12, 14]


def test_getting_lost_makes_the_stage_longer():
    parado = estagio(atraso_pct=50, atraso_horas=4)
    assert (andar(parado).horas, andar(parado).dias) == (28, 3.5)
    assert viagem.perder_rumo(dado(3)) == 30


def test_pace_and_rain_change_the_tests():
    pantano = estagio(terreno="Pântano")
    # Lento dá Vantagem: vale o 17.
    resultado = viagem.testar(pantano, "orientar", 2, dado(4, 17))
    assert (resultado.dados, resultado.total, resultado.sucesso) == ([4, 17], 19, True)
    # A chuva forte anula a Vantagem em Percepção, mas não em Sobrevivência.
    pantano.clima = Clima(precipitacao="Forte")
    assert viagem.testar(pantano, "procurar", 0, dado(4, 17)).dados == [4]
    assert viagem.testar(pantano, "rastrear", 0, dado(4, 17)).dados == [4, 17]
    assert viagem.testar(pantano, "orientar", 0, dado(4, 17), vantagem=-1).dados == [4]
    assert viagem.testar(pantano, "orientar", 9, dado(1), total=15).total == 15


@pytest.mark.parametrize(
    ("dados", "clima"),
    [
        ((1, 1, 1), Clima()),
        ((15, 4, 13, 18), Clima("20 °C mais frio que o normal", "Fraco", "Forte")),
        ((20, 2, 20, 12), Clima("10 °C mais quente que o normal", "Forte", "Nenhuma")),
    ],
)
def test_weather_uses_one_die_for_each_column(dados, clima):
    assert viagem.sortear_clima(dado(*dados)) == clima


def test_food_and_water_follow_the_size_and_the_days():
    grupo = [Viajante("a", "Pato"), Viajante("b", "Cavalo", quantidade=2, tamanho="Grande")]
    v = Viagem(viajantes=grupo, estagios=[estagio()], comida_kg=20, agua_l=50)
    # Dois dias: 4,5 kg e 36 L por dia.
    linhas = viagem.concluir(v, v.estagios[0])
    assert (v.comida_kg, v.agua_l) == (11, 0)
    assert "Faltaram 22 L de água" in " ".join(linhas)
    assert v.estagios[0].concluido
    assert viagem.achar_suprimentos(1, 2, dado(3)) == (4, 32)
    assert viagem.achar_suprimentos(1, 0.2, dado(3)) == (2, 16)
    assert viagem.achar_suprimentos(-3, 1, dado(1)) == (0, 0)


# Perseguição


def corrida(**campos):
    pato = Corredor("pato", "Pato", "presa", 15, posicao=18, furtividade=3)
    ganso = Corredor("ganso", "Ganso", "perseguidor", 10, percepcao_passiva=12)
    return Perseguicao(corredores=[ganso, pato], **campos)


SEM_COMPLICACAO = 12


def test_turns_follow_initiative_and_the_chaser_stops_beside_the_prey():
    p = corrida()
    assert da_vez(p).nome == "Pato"
    jogar_turno(p, Turno(corridas=1), dado(SEM_COMPLICACAO))
    assert p.corredores[1].posicao == 36
    jogar_turno(p, Turno(corridas=4), dado(SEM_COMPLICACAO))
    ganso = p.corredores[0]
    # 45 metros de movimento, mas a presa está a 36.
    assert (ganso.posicao, p.fase, lider(p)) == (36, "fuga", ganso)
    with pytest.raises(AcaoInvalida):
        jogar_turno(p, Turno(), dado(1))


def test_extra_dashes_ask_for_a_save_and_five_levels_end_it():
    p = corrida()
    pato = p.corredores[1]
    pato.constituicao, pato.exaustao_inicial = -5, 3
    assert pato.corridas_livres == 1
    # A segunda corrida pede a salvaguarda: 15 − 6 de Exaustão falha na CD 10.
    jogar_turno(p, Turno(corridas=2), dado(15, SEM_COMPLICACAO))
    assert (pato.exaustao, pato.metros, pato.situacao) == (1, 7.5, "ativo")
    jogar_turno(p, Turno(), dado(SEM_COMPLICACAO))
    tentar_fuga(p, [], dado(1))
    jogar_turno(p, Turno(corridas=1), dado(1, SEM_COMPLICACAO))
    assert (pato.situacao, p.fase) == ("desistiu", "encerrada")


def test_the_complication_hits_the_next_in_line():
    p = corrida()
    jogar_turno(p, Turno(), dado(2))
    ganso = p.corredores[0]
    assert ganso.complicacao == 2
    with pytest.raises(AcaoInvalida, match="multidão"):
        jogar_turno(p, Turno(resposta="Sabedoria"), dado(1))
    # Falha: 3 metros de terreno difícil custam 3 a mais.
    jogar_turno(p, Turno(resposta="Força"), dado(9, SEM_COMPLICACAO))
    assert (ganso.posicao, ganso.complicacao) == (15, None)


@pytest.mark.parametrize(
    ("ambiente", "numero", "turno", "dados", "metros"),
    [
        ("urbana", 4, Turno(resposta="Destreza"), (9, 12), 14),
        ("urbana", 4, Turno(resposta="Destreza"), (10, 12), 18),
        ("urbana", 5, Turno(resposta="Carisma", total=14), (2, 2, 12), 15),
        ("natureza", 1, Turno(), (12,), 18),
        ("natureza", 3, Turno(resposta="Constituição"), (1, 12), 9),
        ("natureza", 4, Turno(resposta="Destreza"), (1, 6, 12), 14),
        ("natureza", 5, Turno(resposta="metros"), (12,), 15),
        ("natureza", 6, Turno(resposta="Carisma"), (1, 12), 18),
    ],
)
def test_each_failure_has_its_price(ambiente, numero, turno, dados, metros):
    p = corrida(ambiente=ambiente)
    p.corredores[1].complicacao = numero
    jogar_turno(p, turno, dado(*dados))
    assert p.corredores[1].posicao == 18 + metros


def test_escape_needs_more_than_the_best_passive_perception():
    def fugir(fuga, *dados):
        p = corrida(fase="fuga")
        tentar_fuga(p, [fuga], dado(*dados))
        return p.corredores[1].situacao, p.fase, p.rodada

    # 9 + 3 empata com 12 e não basta.
    assert fugir(Fuga("pato"), 9) == ("ativo", "turnos", 2)
    assert fugir(Fuga("pato"), 10) == ("escapou", "encerrada", 2)
    assert fugir(Fuga("pato", vantagem=-1), 20, 9)[0] == "ativo"
    assert fugir(Fuga("pato", vantagem=1), 20, 9)[0] == "escapou"
    assert fugir(Fuga("pato", a_vista=True), 20)[0] == "ativo"


# API, sem os livros


@pytest.fixture
def pato(client):
    ficha = FichaDados(nivel=3).model_dump(mode="json")
    estado = {**EstadoDados().model_dump(mode="json"), "exaustao": 1}
    with Session(client.app.state.database.engine) as session:
        item = Personagem(nome="Pato", ficha=ficha, estado=estado)
        session.add(item)
        session.commit()
        return item.id


def test_a_journey_from_start_to_end(client, pato):
    novo = client.post("/api/viagens", json={"nome": "Até a lagoa"}).json()
    url = f"/api/viagens/{novo['id']}"
    client.post(f"{url}/viajantes", json={"personagem_id": pato})
    assert client.post(f"{url}/viajantes", json={"personagem_id": pato}).status_code == 409
    assert client.post(f"{url}/viajantes", json={}).status_code == 422
    client.post(f"{url}/viajantes", json={"nome": "Mula", "tamanho": "Grande"})
    detalhe = client.patch(url, json={"comida_kg": 10, "agua_l": 5}).json()
    # Exaustão 1 tira 2 do teste.
    assert detalhe["viajantes"][0]["sobrevivencia"] == -2
    assert (detalhe["comida_por_dia"], detalhe["agua_por_dia"]) == (2.5, 20)

    etapa = f"{url}/estagios/{detalhe['estado']['estagios'][0]['id']}"
    assert client.post(f"{etapa}/concluir").status_code == 422
    plano = {"fim": "Lagoa", "distancia_km": 36, "terreno": "Floresta"}
    assert client.patch(etapa, json=plano).json()["andamentos"][0]["dias"] == 1
    assert client.patch(etapa, json={"terreno": "Lua"}).status_code == 422
    assert client.post(f"{etapa}/clima").json()["estado"]["estagios"][0]["clima"]
    viajante = detalhe["viajantes"][0]["id"]
    teste = {"desafio": "forragear", "viajante_id": viajante, "total": 20}
    achou = client.post(f"{etapa}/testes", json=teste).json()["estado"]
    assert achou["comida_kg"] > 10
    assert client.post(f"{etapa}/testes", json=teste).status_code == 409
    perdido = client.post(f"{etapa}/testes", json={**teste, "desafio": "orientar", "total": 1})
    assert perdido.json()["estado"]["estagios"][0]["atraso_pct"] >= 10
    client.post(f"{etapa}/distancia")

    fim = client.post(f"{etapa}/concluir").json()
    assert fim["situacao"] == "1 de 1 estágios concluídos"
    assert len(fim["estado"]["estagios"][0]["registro"]) >= 5
    assert client.post(f"{etapa}/clima").status_code == 409
    mais = client.post(f"{url}/estagios").json()["estado"]["estagios"][1]
    assert (mais["inicio"], mais["terreno"], mais["concluido"]) == ("Lagoa", "Floresta", False)

    client.delete(url)
    assert client.get("/api/viagens").json() == []
    assert client.patch(url, json={"nome": "Outra"}).status_code == 409
    assert client.post(f"{url}/restaurar").json()["excluido_em"] is None


def test_a_chase_can_be_undone(client, pato):
    novo = client.post("/api/perseguicoes", json={"nome": "No mercado"}).json()
    url = f"/api/perseguicoes/{novo['id']}"
    presa = {"personagem_id": pato, "lado": "presa", "posicao": 30, "iniciativa": 20}
    client.post(f"{url}/participantes", json=presa)
    assert client.post(f"{url}/turno", json={}).status_code == 409
    guarda = {"nome": "Guarda", "lado": "perseguidor", "iniciativa": 5, "percepcao_passiva": 60}
    antes = client.post(f"{url}/participantes", json=guarda).json()
    assert (antes["da_vez"], antes["ordem"][0]["distancia"]) == (antes["ordem"][0]["id"], 30)
    depois = client.post(f"{url}/turno", json={"corridas": 0, "metros": 5}).json()
    assert depois["ordem"][0]["distancia"] == 35
    assert client.post(f"{url}/desfazer").json()["estado"] == antes["estado"]

    assert client.post(f"{url}/fuga", json={}).status_code == 409
    corredor = antes["ordem"][0]["id"]
    fim = client.patch(f"{url}/participantes/{corredor}", json={"situacao": "alcancada"}).json()
    assert (fim["estado"]["fase"], fim["situacao"]) == ("encerrada", "Encerrada")
    sem = client.delete(f"{url}/participantes/{corredor}").json()
    assert (len(sem["ordem"]), sem["lider"]) == (1, None)


def test_own_traps_keep_the_numbers_of_the_table(client):
    lista = client.get("/api/armadilhas").json()
    assert (lista["itens"], len(lista["construir"])) == ([], 8)
    dados = {"gravidade": "mortal", "cd": 15, "dano": "2d10", "tipo_dano": "ígneo"}
    nova = client.post("/api/armadilhas/proprias", json={"nome": "Pato de fogo", "dados": dados})
    assert nova.status_code == 201
    url = f"/api/armadilhas/proprias/{nova.json()['id']}"
    ruim = {"nome": "Pato", "dados": {"dano": "muito"}}
    assert client.put(url, json=ruim).status_code == 422
    assert client.delete(url).json()["excluido_em"]
    # Itens mágicos próprios moram na mesma tabela e não se misturam.
    assert client.get("/api/itens-magicos/proprios?excluidos=true").json() == []
    assert client.post(f"{url}/restaurar").json()["dados"]["tipo_dano"] == "ígneo"


def test_constants_are_consistent():
    assert set(viagem.AGUA) == set(viagem.COMIDA)
    assert set(perseguicao.COMPLICACOES) == {"urbana", "natureza"}

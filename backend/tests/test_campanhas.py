from fastapi.testclient import TestClient

from app.main import create_app
from app.models import Historico


def create(client, **data):
    response = client.post("/api/campanhas", json={"nome": "Costa da Névoa", **data})
    assert response.status_code == 201
    return response.json()


def test_campaign_survives_restart(settings):
    with TestClient(create_app(settings), base_url="http://127.0.0.1") as first:
        created = create(first, cenario="Mundo próprio", notas_mestre="O barão é o vilão.")
    with TestClient(create_app(settings), base_url="http://127.0.0.1") as second:
        assert second.get(f"/api/campanhas/{created['id']}").json() == created


def test_dates_are_returned_in_utc(client):
    assert create(client)["criado_em"].endswith("Z")


def test_update_changes_only_sent_fields(client):
    created = create(client, descricao="Original")
    url = f"/api/campanhas/{created['id']}"
    updated = client.patch(url, json={"nome": "  Novo nome  "}).json()
    assert updated["nome"] == "Novo nome"
    assert updated["descricao"] == "Original"
    assert client.patch(url, json={"descricao": ""}).json()["descricao"] == ""


def test_invalid_data_is_rejected(client):
    assert client.post("/api/campanhas", json={"nome": "   "}).status_code == 422
    assert client.post("/api/campanhas", json={"nome": "x" * 121}).status_code == 422
    assert client.post("/api/campanhas", json={"nome": "A", "outro": 1}).status_code == 422
    url = f"/api/campanhas/{create(client)['id']}"
    assert client.patch(url, json={"nome": ""}).status_code == 422
    assert client.patch(url, json={"nome": None}).status_code == 422


def test_deleted_campaign_goes_to_trash_and_comes_back(client):
    url = f"/api/campanhas/{create(client)['id']}"
    assert client.delete(url).status_code == 200
    assert client.get("/api/campanhas").json() == []
    assert len(client.get("/api/campanhas?excluidas=true").json()) == 1
    assert client.patch(url, json={"nome": "Outro"}).status_code == 409
    assert client.post(f"{url}/restaurar").status_code == 200
    assert len(client.get("/api/campanhas").json()) == 1
    assert client.post(f"{url}/restaurar").status_code == 409


def test_missing_campaign_returns_404(client):
    response = client.get("/api/campanhas/inexistente")
    assert response.status_code == 404
    assert response.json() == {"detail": "Campanha não encontrada."}


def test_list_does_not_expose_dm_notes(client):
    create(client, notas_mestre="segredo")
    assert "notas_mestre" not in client.get("/api/campanhas").json()[0]


def test_history_keeps_previous_values(client):
    created = create(client, descricao="Antes")
    url = f"/api/campanhas/{created['id']}"
    client.patch(url, json={"descricao": "Depois"})
    client.patch(url, json={"descricao": "Depois"})
    session = next(client.app.state.database.session())
    rows = session.query(Historico).order_by(Historico.criado_em).all()
    assert [row.acao for row in rows] == ["criar", "editar"]
    assert rows[1].antes == {"descricao": "Antes"}
    assert rows[1].depois == {"descricao": "Depois"}

import json

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext

from app.core.config import ROOT
from app.models import Base


def test_migrations_match_models(client):
    with client.app.state.database.engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_status(client, settings):
    data = client.get("/api/situacao").json()
    assert data["aplicativo"] == "dnd-master-assistant"
    assert data["pasta_dados"] == str(settings.data_dir)


@pytest.mark.parametrize("origin", ["https://exemplo.com", "null", "http://127.0.0.1.evil.com"])
def test_other_sites_cannot_write(client, origin):
    response = client.post("/api/campanhas", json={"nome": "X"}, headers={"Origin": origin})
    assert response.status_code == 403
    assert client.get("/api/campanhas").json() == []


def test_own_interface_can_write(client):
    response = client.post(
        "/api/campanhas", json={"nome": "X"}, headers={"Origin": "http://127.0.0.1:8765"}
    )
    assert response.status_code == 201


def test_unknown_host_is_rejected(client):
    assert client.get("/api/situacao", headers={"Host": "evil.com"}).status_code == 400


def test_interface_is_served(client, settings):
    assert client.get("/").status_code == 503
    (settings.frontend_dist / "assets").mkdir(parents=True)
    (settings.frontend_dist / "index.html").write_text("<p>app</p>")
    (settings.frontend_dist / "assets" / "a.js").write_text("1")
    (settings.frontend_dist.parent / "segredo.txt").write_text("segredo")
    assert client.get("/campanhas/123").text == "<p>app</p>"
    script = client.get("/assets/a.js")
    assert script.text == "1"
    assert script.headers["content-type"].startswith("text/javascript")
    assert client.get("/assets/antigo.js").status_code == 404
    assert client.get("/api/nada").status_code == 404
    assert "segredo" not in client.get("/..%2Fsegredo.txt").text


def test_errors_are_logged_without_leaking(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.services.campanhas import CampanhaService

    def fail(self, **_):
        raise RuntimeError("detalhe interno")

    monkeypatch.setattr(CampanhaService, "list", fail)
    app = create_app(settings)
    with TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False) as client:
        response = client.get("/api/campanhas")
    assert response.status_code == 500
    assert "detalhe interno" not in response.text
    assert "detalhe interno" in (settings.log_dir / "app.log").read_text(encoding="utf-8")


def test_frontend_types_match_api(client):
    saved = ROOT / "frontend" / "src" / "types" / "openapi.json"
    assert json.loads(saved.read_text(encoding="utf-8")) == client.app.openapi(), (
        "Execute scripts/gerar_tipos.py"
    )

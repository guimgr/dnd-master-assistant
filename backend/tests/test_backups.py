import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app.core.errors import AppError, NotFoundError
from app.main import create_app


def names(client):
    return [item["nome"] for item in client.get("/api/campanhas").json()]


def run_sql(path, sql):
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(sql)
        connection.commit()


def test_backup_is_restored(client):
    client.post("/api/campanhas", json={"nome": "Antes"})
    backup = client.post("/api/backups").json()
    client.post("/api/campanhas", json={"nome": "Depois"})

    result = client.post(f"/api/backups/{backup['nome']}/restaurar")
    assert result.status_code == 200
    assert names(client) == ["Antes"]

    # A própria restauração pode ser desfeita.
    client.post(f"/api/backups/{result.json()['backup_anterior']}/restaurar")
    assert sorted(names(client)) == ["Antes", "Depois"]


def test_database_accepts_writes_after_restore(client):
    backup = client.post("/api/backups").json()
    client.post(f"/api/backups/{backup['nome']}/restaurar")
    assert client.post("/api/campanhas", json={"nome": "Nova"}).status_code == 201
    assert names(client) == ["Nova"]


def test_backup_list_is_newest_first(client):
    created = [client.post("/api/backups").json()["nome"] for _ in range(3)]
    assert [item["nome"] for item in client.get("/api/backups").json()] == created[::-1]


@pytest.mark.parametrize("name", ["../../database/campanhas.db", "campanhas.db", "outro.txt"])
def test_restore_rejects_names_outside_pattern(client, name):
    with pytest.raises(NotFoundError):
        client.app.state.backups.restore(name)


def test_damaged_backup_does_not_touch_data(client, settings):
    client.post("/api/campanhas", json={"nome": "Intacta"})
    backup = client.post("/api/backups").json()["nome"]
    (settings.backup_dir / backup).write_bytes(b"isto nao e um banco" * 100)
    response = client.post(f"/api/backups/{backup}/restaurar")
    assert response.status_code == 400
    assert "danificado" in response.json()["detail"]
    assert names(client) == ["Intacta"]


def test_backup_from_newer_version_is_rejected(client, settings):
    backup = client.post("/api/backups").json()["nome"]
    run_sql(settings.backup_dir / backup, "UPDATE alembic_version SET version_num = '9999'")
    response = client.post(f"/api/backups/{backup}/restaurar")
    assert response.status_code == 400
    assert "mais nova" in response.json()["detail"]


def test_failed_restore_returns_to_previous_state(client, monkeypatch):
    client.post("/api/campanhas", json={"nome": "Antes"})
    backup = client.post("/api/backups").json()["nome"]
    client.post("/api/campanhas", json={"nome": "Depois"})

    def fail():
        raise RuntimeError("migração falhou")

    monkeypatch.setattr(client.app.state.database, "upgrade", fail)
    with pytest.raises(RuntimeError):
        client.post(f"/api/backups/{backup}/restaurar")
    assert sorted(names(client)) == ["Antes", "Depois"]


def test_pending_migration_creates_backup_first(settings, monkeypatch):
    app = create_app(settings)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        client.post("/api/campanhas", json={"nome": "Antiga"})
        assert client.get("/api/backups").json() == []
        monkeypatch.setattr("app.services.backups.head_revision", lambda: "0002")
        client.app.state.backups.migrate()
        assert [item["motivo"] for item in client.get("/api/backups").json()] == ["migracao"]


def test_database_from_newer_version_is_not_opened(settings):
    with TestClient(create_app(settings), base_url="http://127.0.0.1"):
        pass
    run_sql(settings.database_path, "UPDATE alembic_version SET version_num = '9999'")
    with pytest.raises(AppError, match="mais nova"):
        with TestClient(create_app(settings), base_url="http://127.0.0.1"):
            pass

import os
import sqlite3
import time
from contextlib import closing
from datetime import timedelta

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
        monkeypatch.setattr("app.services.backups.head_revision", lambda: "9999")
        client.app.state.backups.migrate()
        assert [item["motivo"] for item in client.get("/api/backups").json()] == ["migracao"]


def test_database_from_newer_version_is_not_opened(settings):
    with TestClient(create_app(settings), base_url="http://127.0.0.1"):
        pass
    run_sql(settings.database_path, "UPDATE alembic_version SET version_num = '9999'")
    with pytest.raises(AppError, match="mais nova"):
        with TestClient(create_app(settings), base_url="http://127.0.0.1"):
            pass


DAY = timedelta(days=1)


def age(path, days):
    past = time.time() - days * 86_400
    os.utime(path, (past, past))


def test_automatic_backup_only_when_due_and_changed(client, settings):
    backups = client.app.state.backups
    assert backups.create_if_due(DAY).motivo == "automatico", "o primeiro sai na hora"
    client.post("/api/campanhas", json={"nome": "Nova"})
    assert backups.create_if_due(DAY) is None, "ainda não passou um dia"

    first = next(settings.backup_dir.glob("*.db"))
    old = first.rename(first.with_name("campanhas-20200101-000000-000000-automatico.db"))
    assert backups.create_if_due(DAY).motivo == "automatico"
    assert old.is_file(), "os antigos ficam"

    for path in settings.backup_dir.glob("campanhas-202[1-9]*.db"):
        path.unlink()
    for path in settings.database_path.parent.glob("campanhas.db*"):
        age(path, 365 * 20)
    assert backups.create_if_due(DAY) is None, "nada mudou desde o último"


def test_automatic_backup_runs_when_the_app_opens(settings):
    app = create_app(settings.model_copy(update={"backup_hours": 24}))
    with TestClient(app, base_url="http://127.0.0.1") as client:
        for _ in range(50):
            found = client.get("/api/backups").json()
            if found:
                break
            time.sleep(0.05)
    assert [item["motivo"] for item in found] == ["automatico"]

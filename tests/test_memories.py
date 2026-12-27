import os
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["AUTH_ENABLED"] = "false"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"

from fastapi.testclient import TestClient

from app.main import app

with TestClient(app) as client:
    r = client.post("/api/memories", json={"content": "I prefer Python", "category": "preference"})
    assert r.status_code == 201, r.text
    url = f"/api/memories/{r.json()['id']}"

    assert len(client.get("/api/memories?q=python").json()["memories"]) == 1
    assert client.get("/api/memories?category=project").json()["memories"] == []
    assert client.patch(url, json={"content": "I prefer Rust"}).json()["content"] == "I prefer Rust"
    assert client.patch(url, json={"content": "  "}).status_code == 422
    assert client.patch(url, json={"content": None}).status_code == 422

    r = client.patch(url, json={"expires_at": "2030-01-01T05:30:00+05:30"})
    assert r.json()["expires_at"] == "2030-01-01 00:00:00"
    assert client.patch(url, json={"expires_at": None}).json()["expires_at"] is None

    bad = {"content": "x", "source_conversation_id": 999}
    assert client.post("/api/memories", json=bad).status_code == 404
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404

print("memory API tests passed")

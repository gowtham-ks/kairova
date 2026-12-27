import os
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["AUTH_ENABLED"] = "false"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"
os.environ["BACKUP_KEEP"] = "3"

from fastapi.testclient import TestClient

from app.main import app

with TestClient(app) as client:
    mid = client.post("/api/memories", json={"content": "keep me"}).json()["id"]
    name = client.post("/api/backups").json()["name"]
    client.delete(f"/api/memories/{mid}")

    url = f"/api/backups/{name}/restore"
    assert client.post(url, json={"confirm": False}).status_code == 422
    result = client.post(url, json={"confirm": True})
    assert result.status_code == 200, result.text
    assert client.get(f"/api/memories/{mid}").json()["content"] == "keep me"
    assert result.json()["safety_backup"] != name

    missing = "/api/backups/kairova-20000101-000000-000000.db/restore"
    assert client.post(missing, json={"confirm": True}).status_code == 404
    for _ in range(3):
        client.post("/api/backups")
    assert len(client.get("/api/backups").json()["backups"]) == 3

print("backup tests passed")

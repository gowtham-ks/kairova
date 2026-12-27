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
    r = client.post("/api/conversations")
    assert r.status_code == 201, r.text
    url = f"/api/conversations/{r.json()['id']}"

    assert client.get(url).json()["messages"] == []
    assert client.patch(url, json={"title": "Python ideas"}).json()["title"] == "Python ideas"
    assert client.patch(url, json={"title": "   "}).status_code == 422
    assert len(client.get("/api/conversations?q=python").json()["conversations"]) == 1
    assert client.get("/api/conversations?q=%25").json()["conversations"] == []
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404

print("conversation API tests passed")

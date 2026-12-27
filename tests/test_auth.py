import os
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"
os.environ["AUTH_FILE"] = f"{tmp.name}/auth.json"
os.environ["AUTH_ENABLED"] = "true"
os.environ["BACKUP_INTERVAL_HOURS"] = "0"

from fastapi.testclient import TestClient

from app.main import app
from app.services import auth

URL = "/api/conversations"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


with TestClient(app) as client:
    assert client.get(URL).status_code == 503
    auth.set_password("correct horse battery")
    assert client.get("/").status_code == 200
    assert client.get(URL).status_code == 401

    r = client.post("/api/auth/login", json={"password": "correct horse battery"})
    token = r.json()["access_token"]
    assert client.get(URL, headers=bearer(token)).status_code == 200
    assert client.get(URL, headers=bearer(token + "x")).status_code == 401
    expired = auth.issue(auth.load()["secret"], -1)
    assert client.get(URL, headers=bearer(expired)).status_code == 401

    assert client.post("/api/auth/logout-all", headers=bearer(token)).status_code == 204
    assert client.get(URL, headers=bearer(token)).status_code == 401

    for _ in range(5):
        assert client.post("/api/auth/login", json={"password": "wrong"}).status_code == 401
    r = client.post("/api/auth/login", json={"password": "correct horse battery"})
    assert r.status_code == 429

print("auth tests passed")

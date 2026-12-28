import os
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["AUTH_ENABLED"] = "false"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"
os.environ["BACKUP_INTERVAL_HOURS"] = "0"

import json

from fastapi.testclient import TestClient

from app.engines.ollama import ollama
from app.main import app


async def fake(model, messages):
    yield json.dumps({"message": {"content": "ok"}, "done": True})


ollama.chat = fake

with TestClient(app) as client:
    for text in ("Remember that I love Python", "remember: I love Python", "Do you remember me?"):
        client.post("/api/chat", json={"messages": [{"role": "user", "content": text}]})
    saved = client.get("/api/memories").json()["memories"]
    assert [m["content"] for m in saved] == ["I love Python"]

print("remember tests passed")

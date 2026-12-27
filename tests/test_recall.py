import asyncio
import json
import os
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["AUTH_ENABLED"] = "false"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"

from fastapi.testclient import TestClient

from app.engines.ollama import ollama
from app.main import app
from app.services import memories

seen = []


async def fake(model, messages):
    seen.append(messages)
    yield json.dumps({"message": {"content": "ok"}, "done": True})


ollama.chat = fake

with TestClient(app) as client:
    client.post("/api/memories", json={"content": "I prefer Python"})
    client.post("/api/memories", json={"content": "Old fact", "expires_at": "2000-01-01T00:00:00Z"})
    client.post("/api/memories", json={"content": "I like tea"})
    body = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "Suggest a Python project"}]}).text
    cid = json.loads(body.split("\n")[0][6:])["conversation_id"]

    system = seen[0][0]
    assert system["role"] == "system"
    assert "Python" in system["content"] and "Old fact" not in system["content"]
    saved = client.get(f"/api/conversations/{cid}").json()["messages"]
    assert [m["role"] for m in saved] == ["user", "assistant"]

assert asyncio.run(memories.relevant("python", 16)) == ["I prefer Python"]
print("recall tests passed")

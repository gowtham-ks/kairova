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

from app.api.chat import ChatRequest, chat
from app.engines.ollama import ollama
from app.main import app
from app.services import conversations as service

seen = []


async def fake(model, messages):
    seen.append(messages)
    for text in ("Hello ", "there"):
        yield json.dumps({"message": {"content": text, "thinking": "secret"}})
    yield json.dumps({"done": True, "model": model})


async def broken(model, messages):
    raise RuntimeError("private detail")
    yield


def ask(client, text, cid=None):
    return client.post("/api/chat", json={
        "conversation_id": cid, "messages": [{"role": "user", "content": text}]})


with TestClient(app) as client:
    ollama.chat = fake
    body = ask(client, "My name is Sam").text
    assert "secret" not in body and "[DONE]" in body
    cid = json.loads(body.split("\n")[0][6:])["conversation_id"]

    ask(client, "What is my name?", cid)
    assert [m["role"] for m in seen[-1]] == ["user", "assistant", "user"]
    saved = client.get(f"/api/conversations/{cid}").json()
    assert saved["title"] == "My name is Sam" and len(saved["messages"]) == 4
    assert ask(client, "x", 999).status_code == 404

    ollama.chat = broken
    body = ask(client, "fail", cid).text
    assert "Generation failed" in body and "private detail" not in body
    assert client.get(f"/api/conversations/{cid}").json()["messages"][-1]["content"] == "fail"


async def interrupted():
    ollama.chat = fake
    response = await chat(ChatRequest(messages=[{"role": "user", "content": "stop early"}]))
    stream = response.body_iterator
    first = await anext(stream)
    await anext(stream)
    await stream.aclose()
    cid = json.loads(first[6:])["conversation_id"]
    assert (await service.messages(cid))[-1]["content"] == "Hello "


asyncio.run(interrupted())

history = [{"role": "user", "content": "a" * 50}, {"role": "assistant", "content": "b" * 50},
           {"role": "user", "content": "c" * 50}]
assert service.trim_context(history, 120) == history[-1:]
print("chat tests passed")

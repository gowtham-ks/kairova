import json
import logging
import re
import sqlite3
from typing import Literal

import anyio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.config import settings
from app.engines.ollama import ollama
from app.services import conversations as service, memories

router = APIRouter(tags=["chat"])
log = logging.getLogger("uvicorn.error")


REMEMBER = re.compile(r"^\s*(?:please\s+)?remember(?:\s+that\s+|\s*:\s*)(.+)", re.I | re.S)


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    conversation_id: int | None = None
    model: str | None = None
    effort: Literal["low", "medium", "high"] = "medium"
    temperature: float | None = Field(None, ge=0, le=1.5)
    use_memory: bool = True
    instructions: str = Field("", max_length=1000)
    messages: list[Message] = Field(min_length=1)


def sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


@router.post("/api/chat")
async def chat(request: ChatRequest):
    if request.messages[-1].role != "user":
        raise HTTPException(422, "The last message must be from the user")

    new = [m.model_dump() for m in request.messages]
    cid = request.conversation_id
    if cid is None:
        first = next(m["content"] for m in new if m["role"] == "user")
        cid = (await service.create(service.make_title(first)))["id"]
    else:
        if not await service.get(cid):
            raise HTTPException(404, "Conversation not found")
        new = new[-1:]  # earlier turns are already stored

    await service.add_messages(cid, new)
    wanted = REMEMBER.match(new[-1]["content"])
    if wanted:
        fact = wanted.group(1).strip()[:1000]
        if fact and fact not in await memories.relevant(fact, 10**9):
            await memories.create(fact, "general", None, cid)
    recalled = memories.prompt(
        await memories.relevant(new[-1]["content"], settings.MEMORY_MAX_CHARS)) if request.use_memory else ""
    context = service.trim_context(
        await service.messages(cid), settings.CONTEXT_MAX_CHARS - len(recalled))
    context = memories.inject(context, recalled)
    style = request.instructions.strip()
    if request.effort == "low":
        style = f"{style}\nAnswer briefly.".strip()
    context = memories.inject(context, style)
    extra, options = {}, {}
    if request.effort == "high":
        extra["think"] = True
    if request.effort == "low":
        options["num_predict"] = 400
    if request.temperature is not None:
        options["temperature"] = request.temperature
    if options:
        extra["options"] = options
    model = request.model or settings.OLLAMA_DEFAULT_MODEL

    async def generate():
        reply = []
        try:
            yield sse({"conversation_id": cid})
            async for line in ollama.chat(model, context, **extra):
                data = json.loads(line)
                if "error" in data:
                    raise RuntimeError(data["error"])
                text = data.get("message", {}).get("content", "")
                if text:
                    reply.append(text)
                    yield sse({"content": text})
                if data.get("done"):
                    yield sse({"done": True, "model": data.get("model"),
                               "eval_count": data.get("eval_count")})
            yield "data: [DONE]\n\n"
        except Exception:
            log.exception("Chat generation failed")
            yield sse({"error": "Generation failed"})
        finally:
            # Save whatever arrived, even if the client disconnected
            if reply:
                with anyio.CancelScope(shield=True):
                    try:
                        await service.add_messages(
                            cid, [{"role": "assistant", "content": "".join(reply)}])
                    except sqlite3.IntegrityError:
                        pass  # conversation was deleted mid-reply

    return StreamingResponse(generate(), media_type="text/event-stream")

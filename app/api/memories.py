from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, StringConstraints

from app.services import conversations, memories as service

router = APIRouter(prefix="/api/memories", tags=["memories"])

Content = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
Category = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


class CreateBody(BaseModel):
    content: Content
    category: Category = "general"
    expires_at: datetime | None = None
    source_conversation_id: int | None = None


class UpdateBody(BaseModel):
    content: Content = None  # may be omitted, but not null
    category: Category = None
    expires_at: datetime | None = None  # null clears the expiry


def to_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo:
        value = value.astimezone(timezone.utc)
    return value.strftime("%Y-%m-%d %H:%M:%S")


def found(value):
    if not value:
        raise HTTPException(404, "Memory not found")
    return value


@router.post("", status_code=201)
async def create(body: CreateBody):
    source = body.source_conversation_id
    if source is not None and not await conversations.get(source):
        raise HTTPException(404, "Conversation not found")
    return await service.create(body.content, body.category, to_utc(body.expires_at), source)


@router.get("")
async def list_memories(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    category: str | None = None,
    q: str | None = Query(None, max_length=200),
):
    return {"memories": await service.list_all(limit, offset, category, q)}


@router.get("/{memory_id}")
async def get(memory_id: int):
    return found(await service.get(memory_id))


@router.patch("/{memory_id}")
async def update(memory_id: int, body: UpdateBody):
    changes = body.model_dump(exclude_unset=True)
    if "expires_at" in changes:
        changes["expires_at"] = to_utc(body.expires_at)
    return found(await service.update(memory_id, changes))


@router.delete("/{memory_id}", status_code=204)
async def delete(memory_id: int):
    found(await service.delete(memory_id))

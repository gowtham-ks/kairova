from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, StringConstraints

from app.services import conversations as service

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class CreateBody(BaseModel):
    title: Title = "New conversation"


class RenameBody(BaseModel):
    title: Title


def found(value):
    if not value:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return value


@router.post("", status_code=201)
async def create(body: CreateBody | None = None):
    return await service.create((body or CreateBody()).title)


@router.get("")
async def list_conversations(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: str | None = Query(None, max_length=200),
):
    return {"conversations": await service.list_all(limit, offset, q)}


@router.get("/{conversation_id}")
async def get(conversation_id: int):
    conversation = found(await service.get(conversation_id))
    return {**conversation, "messages": await service.messages(conversation_id)}


@router.patch("/{conversation_id}")
async def rename(conversation_id: int, body: RenameBody):
    return found(await service.rename(conversation_id, body.title))


@router.delete("/{conversation_id}", status_code=204)
async def delete(conversation_id: int):
    found(await service.delete(conversation_id))

import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services import backups as service

router = APIRouter(prefix="/api/backups", tags=["backups"])


class RestoreBody(BaseModel):
    confirm: Literal[True]


@router.post("", status_code=201)
def create():
    return service.create()


@router.get("")
def list_backups():
    return {"backups": service.list_all()}


@router.post("/{name}/restore")
def restore(name: str, body: RestoreBody):
    try:
        return service.restore(name)
    except FileNotFoundError:
        raise HTTPException(404, "Backup not found")
    except (ValueError, sqlite3.DatabaseError):
        raise HTTPException(422, "Backup is damaged or incompatible")

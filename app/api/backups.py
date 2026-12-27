import sqlite3
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services import backups as service, sync
from app.storage.gdrive import DriveError

router = APIRouter(prefix="/api/backups", tags=["backups"])


class RestoreBody(BaseModel):
    confirm: Literal[True]
    source: Literal["local", "drive"] = "local"


@router.post("", status_code=201)
def create():
    return service.create()


@router.get("")
def list_backups():
    return {"backups": service.list_all()}


@router.post("/{name}/restore")
def restore(name: str, body: RestoreBody):
    try:
        return service.restore(name, sync.drive if body.source == "drive" else None)
    except FileNotFoundError:
        raise HTTPException(404, "Backup not found")
    except (ValueError, sqlite3.DatabaseError):
        raise HTTPException(422, "Backup is damaged or incompatible")
    except (DriveError, httpx.HTTPError) as error:
        raise HTTPException(502, str(error))

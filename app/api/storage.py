import httpx
from fastapi import APIRouter, HTTPException

from app.services import backups, sync
from app.storage.gdrive import DriveError

router = APIRouter(prefix="/api/storage", tags=["storage"])


@router.get("/drive")
def drive_status():
    if not sync.drive.connected():
        return {"connected": False}
    try:
        items = backups.list_all(sync.drive)
    except (DriveError, httpx.HTTPError) as error:
        raise HTTPException(502, str(error))
    return {"connected": True, **sync.status, "backups": items}


@router.post("/drive/sync")
def drive_sync():
    if not sync.drive.connected():
        raise HTTPException(409, "Google Drive is not connected")
    try:
        sync.run()
    except (DriveError, httpx.HTTPError) as error:
        raise HTTPException(502, str(error))
    return sync.status

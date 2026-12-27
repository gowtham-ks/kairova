import asyncio
import logging
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.services import backups, sync

log = logging.getLogger("uvicorn.error")
CHECK_SECONDS = 600


def due(hours: int) -> bool:
    items = backups.list_all()
    if not items:
        return True
    newest = datetime.strptime(items[0]["name"][8:23], "%Y%m%d-%H%M%S")
    age = datetime.now(timezone.utc) - newest.replace(tzinfo=timezone.utc)
    return age >= timedelta(hours=hours)


async def run():
    while True:
        try:
            if due(settings.BACKUP_INTERVAL_HOURS):
                item = await asyncio.to_thread(backups.create)
                log.info("Automatic backup created: %s", item["name"])
        except Exception:
            log.exception("Automatic backup failed")
        try:
            if sync.drive.connected():
                await asyncio.to_thread(sync.run)
        except Exception:
            log.exception("Drive sync failed")
        await asyncio.sleep(CHECK_SECONDS)

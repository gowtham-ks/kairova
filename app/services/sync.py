import threading
from datetime import datetime, timezone

from app.core.config import settings
from app.services import backups
from app.storage.encrypted import EncryptedStorage
from app.storage.gdrive import GoogleDriveStorage

drive = EncryptedStorage(
    GoogleDriveStorage(settings.GOOGLE_CONFIG_DIR),
    f"{settings.GOOGLE_CONFIG_DIR}/backup.key")
status = {"last_success": None, "last_error": None}
lock = threading.Lock()


def run(remote=None):
    remote = remote or drive
    with lock:
        try:
            local = {i["name"] for i in backups.list_all()}
            there = {i["name"] for i in backups.list_all(remote)}
            keep = set(sorted(local | there, reverse=True)[:settings.BACKUP_KEEP])
            for name in sorted((local & keep) - there):
                remote.save(name, backups.storage.root / name)
            for name in there - keep:
                remote.delete(name)
        except Exception as error:
            status["last_error"] = str(error)
            raise
        status.update(last_success=datetime.now(timezone.utc).isoformat(), last_error=None)

import os
import tempfile
import time

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["AUTH_ENABLED"] = "false"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"
os.environ["BACKUP_INTERVAL_HOURS"] = "24"

from fastapi.testclient import TestClient

from app.main import app
from app.services import backups, scheduler

assert scheduler.due(24)
with TestClient(app):
    for _ in range(50):
        if backups.list_all():
            break
        time.sleep(0.1)

assert len(backups.list_all()) == 1
assert not scheduler.due(24)
print("scheduler tests passed")

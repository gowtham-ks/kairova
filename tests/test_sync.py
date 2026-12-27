import os
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["AUTH_ENABLED"] = "false"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"
os.environ["BACKUP_KEEP"] = "2"

import asyncio

from app.database.engine import initialize_database
from app.services import backups, sync
from app.storage.local import LocalStorage

asyncio.run(initialize_database())
remote = LocalStorage(f"{tmp.name}/remote")


def names(source=None):
    return [i["name"] for i in backups.list_all(source)]


assert not sync.drive.connected()
for _ in range(3):
    backups.create()
    sync.run(remote)
assert names(remote) == names() and len(names()) == 2

newest = names()[0]
backups.storage.delete(newest)  # lost locally, still remote
sync.run(remote)
assert newest in names(remote)
assert backups.restore(newest, remote)["restored"] == newest
print("sync tests passed")

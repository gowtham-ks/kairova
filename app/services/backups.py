import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings
from app.storage.local import LocalStorage

NAME = re.compile(r"kairova-\d{8}-\d{6}-\d{6}\.db")
SCHEMA_VERSION = 1

storage = LocalStorage(settings.BACKUP_DIR)


def copy_database(source, destination):
    with closing(sqlite3.connect(source, timeout=30)) as src, \
         closing(sqlite3.connect(destination, timeout=30)) as dst:
        src.backup(dst)


def verify(path):
    with closing(sqlite3.connect(path)) as db:
        ok = db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        version = db.execute("PRAGMA user_version").fetchone()[0]
    if not ok or version != SCHEMA_VERSION:
        raise ValueError("Backup failed verification")


def list_all(source=None) -> list[dict]:
    items = [i for i in (source or storage).list() if NAME.fullmatch(i["name"])]
    return sorted(items, key=lambda i: i["name"], reverse=True)


def create(prune: bool = True) -> dict:
    name = f"kairova-{datetime.now(timezone.utc):%Y%m%d-%H%M%S-%f}.db"
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / name
        copy_database(settings.DATABASE_PATH, snapshot)
        with closing(sqlite3.connect(snapshot)) as db:
            db.execute("PRAGMA journal_mode = DELETE")  # single self-contained file
        verify(snapshot)
        storage.save(name, snapshot)
    if prune:
        for old in list_all()[settings.BACKUP_KEEP:]:
            storage.delete(old["name"])
    return next(i for i in list_all() if i["name"] == name)


def restore(name: str, source=None) -> dict:
    source = source or storage
    if name not in [i["name"] for i in list_all(source)]:
        raise FileNotFoundError(name)
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / name
        source.fetch(name, snapshot)
        verify(snapshot)
        safety = create(prune=False)
        copy_database(snapshot, settings.DATABASE_PATH)
    with closing(sqlite3.connect(settings.DATABASE_PATH, timeout=30)) as db:
        db.execute("PRAGMA journal_mode = WAL")
    return {"restored": name, "safety_backup": safety["name"]}

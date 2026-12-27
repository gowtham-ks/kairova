import os
import shutil
from pathlib import Path

from app.storage.base import StorageProvider


class LocalStorage(StorageProvider):
    def __init__(self, root: str):
        self.root = Path(root)

    def save(self, name, source):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        part = self.root / f"{name}.part"
        shutil.copyfile(source, part)
        part.chmod(0o600)
        os.replace(part, self.root / name)

    def fetch(self, name, destination):
        shutil.copyfile(self.root / name, destination)

    def list(self):
        if not self.root.exists():
            return []
        return [{"name": p.name, "size": p.stat().st_size}
                for p in self.root.iterdir() if p.is_file() and p.suffix == ".db"]

    def delete(self, name):
        (self.root / name).unlink(missing_ok=True)

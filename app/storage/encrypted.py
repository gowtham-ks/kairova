from pathlib import Path
import tempfile

from cryptography.fernet import Fernet, InvalidToken

from app.storage.base import StorageProvider
from app.storage.gdrive import DriveError


class EncryptedStorage(StorageProvider):
    """Encrypts files before handing them to another provider."""

    def __init__(self, inner: StorageProvider, key_file: str):
        self.inner = inner
        self.key_file = Path(key_file)

    def connected(self) -> bool:
        return self.inner.connected()

    def _cipher(self) -> Fernet:
        if not self.key_file.exists():
            raise DriveError("Backup key is missing")  # never upload unencrypted
        return Fernet(self.key_file.read_bytes().strip())

    def save(self, name, source):
        data = self._cipher().encrypt(Path(source).read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            sealed = Path(tmp) / name
            sealed.write_bytes(data)
            self.inner.save(name, sealed)

    def fetch(self, name, destination):
        cipher = self._cipher()
        with tempfile.TemporaryDirectory() as tmp:
            sealed = Path(tmp) / name
            self.inner.fetch(name, sealed)
            try:
                data = cipher.decrypt(sealed.read_bytes())
            except InvalidToken:
                raise ValueError("Wrong backup key or damaged file")
        Path(destination).write_bytes(data)

    def list(self):
        return self.inner.list()

    def delete(self, name):
        self.inner.delete(name)

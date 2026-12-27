import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

from app.storage.encrypted import EncryptedStorage
from app.storage.local import LocalStorage

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    key, plain, out = tmp / "key", tmp / "plain", tmp / "out"
    key.write_bytes(Fernet.generate_key())
    plain.write_bytes(b"SQLite format 3 secret")
    remote = LocalStorage(str(tmp / "remote"))
    sealed = EncryptedStorage(remote, key)

    sealed.save("a.db", plain)
    assert b"secret" not in (remote.root / "a.db").read_bytes()
    sealed.fetch("a.db", out)
    assert out.read_bytes() == plain.read_bytes()

    key.write_bytes(Fernet.generate_key())
    try:
        sealed.fetch("a.db", out)
    except ValueError:
        pass
    else:
        raise AssertionError("wrong key was accepted")

print("encryption tests passed")

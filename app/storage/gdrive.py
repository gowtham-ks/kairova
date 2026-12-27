import json
from pathlib import Path

import httpx

from app.storage.base import StorageProvider

API = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable"
FOLDER = "application/vnd.google-apps.folder"


class DriveError(Exception):
    pass


class GoogleDriveStorage(StorageProvider):
    def __init__(self, config_dir: str):
        self.client_file = Path(config_dir) / "google_client.json"
        self.token_file = Path(config_dir) / "google_token.json"

    def connected(self) -> bool:
        return self.client_file.exists() and self.token_file.exists()

    def _client(self) -> httpx.Client:
        if not self.connected():
            raise DriveError("Google Drive is not connected")
        data = {**json.loads(self.client_file.read_text()),
                **json.loads(self.token_file.read_text()),
                "grant_type": "refresh_token"}
        r = httpx.post("https://oauth2.googleapis.com/token", data=data, timeout=30)
        if r.status_code != 200:
            raise DriveError("Google sign-in failed; run scripts/google_connect.py again")
        return httpx.Client(
            headers={"Authorization": f"Bearer {r.json()['access_token']}"},
            timeout=60, event_hooks={"response": [self._check]})

    @staticmethod
    def _check(response):
        if response.status_code >= 400:
            raise DriveError(f"Google Drive returned HTTP {response.status_code}")

    def _search(self, client, query) -> list[dict]:
        items, page = [], None
        while True:
            params = {"q": f"{query} and trashed = false",
                      "fields": "nextPageToken, files(id, name, size)", "pageSize": 100}
            if page:
                params["pageToken"] = page
            data = client.get(API, params=params).json()
            items += data.get("files", [])
            page = data.get("nextPageToken")
            if not page:
                return items

    def _folder(self, client) -> str:
        parent = "root"
        for name in ("KAIROVA", "backups"):
            found = self._search(
                client, f"name = '{name}' and mimeType = '{FOLDER}' and '{parent}' in parents")
            if found:
                parent = found[0]["id"]
            else:
                body = {"name": name, "mimeType": FOLDER, "parents": [parent]}
                parent = client.post(API, json=body).json()["id"]
        return parent

    def _files(self, client, name=None) -> list[dict]:
        query = f"'{self._folder(client)}' in parents"
        if name:
            query += f" and name = '{name}'"
        return self._search(client, query)

    def save(self, name, source):
        with self._client() as client:
            body = {"name": name, "parents": [self._folder(client)]}
            session = client.post(UPLOAD, json=body).headers["Location"]
            client.put(session, content=Path(source).read_bytes())

    def fetch(self, name, destination):
        with self._client() as client:
            found = self._files(client, name)
            if not found:
                raise FileNotFoundError(name)
            r = client.get(f"{API}/{found[0]['id']}", params={"alt": "media"})
            Path(destination).write_bytes(r.content)

    def list(self):
        with self._client() as client:
            return [{"name": f["name"], "size": int(f.get("size", 0))}
                    for f in self._files(client)]

    def delete(self, name):
        with self._client() as client:
            for f in self._files(client, name):
                client.delete(f"{API}/{f['id']}")

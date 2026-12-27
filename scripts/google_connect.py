import json
import os
import time
from getpass import getpass
from pathlib import Path

import httpx

CONFIG = Path(__file__).resolve().parent.parent / "config"
CLIENT = CONFIG / "google_client.json"
TOKEN = CONFIG / "google_token.json"
SCOPE = "https://www.googleapis.com/auth/drive.file"


def save(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)


if CLIENT.exists():
    client = json.loads(CLIENT.read_text())
else:
    client = {"client_id": input("Client ID: ").strip(),
              "client_secret": getpass("Client secret (hidden): ").strip()}

r = httpx.post("https://oauth2.googleapis.com/device/code",
               data={"client_id": client["client_id"], "scope": SCOPE})
if r.status_code != 200:
    raise SystemExit(f"Google refused the request: {r.text}")
code = r.json()
save(CLIENT, client)
print(f"\nOpen {code['verification_url']} and enter: {code['user_code']}\nWaiting...")

wait, deadline = code["interval"], time.time() + code["expires_in"]
while time.time() < deadline:
    time.sleep(wait)
    r = httpx.post("https://oauth2.googleapis.com/token", data={
        **client, "device_code": code["device_code"],
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
    data = r.json()
    if r.status_code == 200:
        break
    if data.get("error") == "slow_down":
        wait += 5
    elif data.get("error") != "authorization_pending":
        raise SystemExit(f"Failed: {data.get('error')}")
else:
    raise SystemExit("The code expired. Run the script again.")

save(TOKEN, {"refresh_token": data["refresh_token"]})
check = httpx.get("https://www.googleapis.com/drive/v3/files",
                  headers={"Authorization": f"Bearer {data['access_token']}"})
if check.status_code != 200:
    raise SystemExit(f"Authorized, but the Drive check failed: {check.text}")
print("Google Drive connected")

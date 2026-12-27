import threading
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.core.config import settings
from app.services import auth

PUBLIC = {"/", "/api/health", "/api/auth/login", "/ui"}
bearer = HTTPBearer(auto_error=False)
router = APIRouter(prefix="/api/auth", tags=["auth"])
lock = threading.Lock()
attempts = {"failed": 0, "locked_until": 0.0}


def configured() -> dict:
    data = auth.load()
    if not data:
        raise HTTPException(503, "No password set; run scripts/set_password.py")
    return data


def require_auth(request: Request,
                 credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not settings.AUTH_ENABLED or request.url.path in PUBLIC:
        return
    data = configured()
    if not credentials or not auth.valid(credentials.credentials, data["secret"]):
        raise HTTPException(401, "Login required", {"WWW-Authenticate": "Bearer"})


class LoginBody(BaseModel):
    password: str = Field(min_length=1, max_length=200)


@router.post("/login")
def login(body: LoginBody):
    data = configured()
    with lock:
        if time.monotonic() < attempts["locked_until"]:
            raise HTTPException(429, "Too many attempts; try again in a minute")
        if not auth.check_password(body.password, data):
            attempts["failed"] += 1
            if attempts["failed"] >= 5:
                attempts.update(failed=0, locked_until=time.monotonic() + 60)
            raise HTTPException(401, "Wrong password")
        attempts["failed"] = 0
    lifetime = settings.SESSION_HOURS * 3600
    return {"access_token": auth.issue(data["secret"], lifetime),
            "token_type": "bearer", "expires_in": lifetime}


@router.post("/logout-all", status_code=204)
def logout_all():
    configured()
    auth.revoke_all()

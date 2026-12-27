from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()
PAGE = Path(__file__).resolve().parent.parent / "web" / "index.html"
CSP = ("default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
       "connect-src 'self'; frame-ancestors 'none'")


@router.get("/ui", include_in_schema=False)
def ui():
    return FileResponse(PAGE, headers={"Content-Security-Policy": CSP})

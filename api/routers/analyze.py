from datetime import datetime
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field


from api.limiter import limiter
from api.api_transform import run_actions
from api.config import ANALYZE_RATE_LIMIT
from api.schemas import UserPublic
from api.security import get_current_user, get_optional_user
from api.templating import templates
from database.database import get_history

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RATE_LIMIT = ANALYZE_RATE_LIMIT


MAX_UPLOAD_BYTES = 1_000_000
Transform = Literal["", "uppercase", "lowercase", "capitalize", "clean-punctuation"]
Statistic = Literal["", "stats", "summary"]


class TextIn(BaseModel):
    text: str = Field(min_length=1)
    transform: Transform = ""
    statistic: Statistic = ""
    frequent: int = Field(5, ge=1, le=10)


class HistoryItem(BaseModel):
    id: int
    raw_text: str
    word_count: int
    character_count: int
    created_at: datetime


router = APIRouter(prefix="/analyze", tags=["analyze"])


def require_action(transform: str, statistic: str) -> None:
    if not transform and not statistic:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Select at least one action"
        )


@router.get("", response_class=HTMLResponse)
def analysis(
    request: Request,
    user: UserPublic = Depends(get_optional_user),
):
    if not user:
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(
        request,
        "index.html",
        {"name": user.full_name, "history": get_history(user.username)},
    )


@router.post("/text")
@limiter.limit(RATE_LIMIT)
def text_result(
    request: Request,
    body: TextIn,
    user: UserPublic = Depends(get_current_user),
):
    require_action(body.transform, body.statistic)
    return run_actions(
        body.text, body.transform, body.statistic, body.frequent, user.username
    )


@router.post("/file")
@limiter.limit(RATE_LIMIT)
def analyze_file(
    request: Request,
    file: UploadFile = File(...),
    transform: Transform = Form(""),
    statistic: Statistic = Form(""),
    frequent: int = Form(5, ge=1, le=10),
    user: UserPublic = Depends(get_current_user),
):
    require_action(transform, statistic)

    raw = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, "File too large (max 1 MB)"
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Select a utf-8 file"
        )

    return {
        "filename": file.filename,
        **run_actions(text, transform, statistic, frequent, user.username),
    }


@router.get("/history", response_model=list[HistoryItem])
def history(request: Request, user: UserPublic = Depends(get_current_user)):
    return get_history(user.username)

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

from api.limiter import  limiter
from api.schemas import UserPublic
from api.security import (
    authenticate_user,
    create_access_token,
    get_optional_user,
    hash_password,
    strong_password,
)
from api.templating import templates
from database.database import create_user, increment_token_version

router = APIRouter(tags=["auth"])


class UserIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    username: str = Field(min_length=3)
    password: str = Field(min_length=6)
    full_name: str | None = None


class UserOut(BaseModel):
    username: str
    full_name: str | None = None


class LoginIn(BaseModel):
    username: str
    password: str


class LoginOut(BaseModel):
    message: str
    user: UserOut


load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RATE_LIMIT = os.environ.get("AUTH_RATE_LIMIT")


@router.get("/")
async def home(user: UserPublic | None = Depends(get_optional_user)):
    return RedirectResponse("/analyze" if user else "/login", status_code=303)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
)
@limiter.limit(RATE_LIMIT)
def register_user(request: Request, user: UserIn):
    if not 3 <= len(user.username) <= 20:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Username must be between 3 and 20 characters",
        )

    if not strong_password(user.password):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Enter strong password, 6 to 20 characters, with uppercase, lowercase, a digit, and one of @$#%",
        )

    hashed = hash_password(user.password)
    if not create_user(user.username, hashed, user.full_name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")

    return user


@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request, error: str | None = None, success: str | None = None
):
    return templates.TemplateResponse(
        request, "login.html", {"error": error, "success": success}
    )


@router.post("/login", response_model=LoginOut)
@limiter.limit(RATE_LIMIT)
def login(request: Request, creds: LoginIn, response: Response):

    user = authenticate_user(creds.username, creds.password)
    if not user:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid credentials",
        )
    access_token = create_access_token(
        {"sub": user.username, "token_version": user.token_version}
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=3600,
    )
    return LoginOut(
        message="login successful",
        user=UserOut(username=user.username, full_name=user.full_name),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Logout")
@limiter.limit(RATE_LIMIT)
def logout(
    request: Request,
    response: Response,
    current_user: UserPublic | None = Depends(get_optional_user),
):
    if current_user:
        increment_token_version(current_user.username)
    response.delete_cookie("access_token")

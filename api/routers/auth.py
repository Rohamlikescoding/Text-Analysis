from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field


from api.schemas import UserPublic
from api.security import (
    authenticate_user,
    create_access_token,
    get_current_user,
    hash_password,
    strong_password,
)
from api.templating import templates
from database.database import create_user, increment_token_version

router = APIRouter(tags=["auth"])


class UserIn(BaseModel):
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


@router.get("/")
async def home(request: Request):
    if request.cookies.get("access_token"):
        return RedirectResponse(url="/analyze", status_code=303)
    return RedirectResponse(url="/login", status_code=303)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
)
def register_user(user: UserIn):
    username = user.username.strip()
    if not 3 <= len(username) <= 20:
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
    if not create_user(username, hashed, user.full_name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")

    return user

    # return RedirectResponse(
    #     url=f'/login?success={quote("Account Created successfully. Use your username and password to login")}',
    #     status_code=303,
    # )


@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request, error: str | None = None, success: str | None = None
):
    return templates.TemplateResponse(
        request, "login.html", {"error": error, "success": success}
    )


@router.post("/login", response_model=LoginOut)
def login(creds: LoginIn, response: Response):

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
def logout(
    response: Response, current_user: UserPublic | None = Depends(get_current_user)
):
    if current_user:
        increment_token_version(current_user.username)
    response.delete_cookie("access_token")
    # return response

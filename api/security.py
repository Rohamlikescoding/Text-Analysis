from datetime import datetime, timedelta, timezone
import re
from typing import Optional

from fastapi import Request
import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash


from api.exceptions import NotAuthenticated
from api.schemas import UserPublic
from api.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from database.database import get_user


def strong_password(password: str) -> bool:
    reg = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$#%])[A-Za-z\d@$#%]{6,20}$"
    pat = re.compile(reg)
    mat = re.search(pat, password)
    return True if mat else False


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return password_hash.verify(plain, hashed)


def create_access_token(
    data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES
) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_user(username: str, password: str) -> Optional[UserPublic]:
    user = get_user(username)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return UserPublic(
        username=user.username,
        full_name=user.full_name,
        token_version=user.token_version,
    )


def _user_from_request(request: Request) -> UserPublic:
    token = request.cookies.get("access_token")
    if not token and request.headers.get("Authorization", "").startswith("Bearer "):
        token = request.headers["Authorization"][7:]
    if not token:
        raise NotAuthenticated("Please log in to continue.")
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except InvalidTokenError:
        raise NotAuthenticated("Could not validate credentials.")

    username = payload.get("sub")
    user = get_user(username) if username else None
    if not user:
        raise NotAuthenticated("Could not validate credentials.")

    if payload.get("token_version") != user.token_version:
        raise NotAuthenticated("Session expired. Please log in again.")

    return UserPublic(
        username=user.username,
        full_name=user.full_name,
        token_version=user.token_version,
    )


def get_current_user(request: Request) -> UserPublic:
    return _user_from_request(request)


def get_optional_user(request: Request) -> UserPublic | None:
    try:
        return _user_from_request(request)
    except NotAuthenticated:
        return None

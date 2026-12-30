from typing import Optional

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None


class UserPublic(BaseModel):
    username: str
    full_name: Optional[str] = None
    token_version: int


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY not set, copy .env.example create and fill it in")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

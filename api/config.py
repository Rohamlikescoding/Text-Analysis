import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY not set, copy .env.example create and fill it in")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

ANALYZE_RATE_LIMIT = os.environ.get("ANALYZE_RATE_LIMIT") or "10/minute"
AUTH_RATE_LIMIT = os.environ.get("AUTH_RATE_LIMIT") or "5/minute"
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded


class NotAuthenticated(Exception):
    def __init__(self, message: str = "Please log in to continue."):
        self.message = message


async def not_authenticated_handler(request: Request, exc: NotAuthenticated):
    response = JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": exc.message},
        headers={"WWW-Authenticate": "Bearer"},
    )
    response.delete_cookie("access_token")
    return response


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(NotAuthenticated, not_authenticated_handler)
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
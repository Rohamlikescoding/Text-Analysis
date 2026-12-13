from contextlib import asynccontextmanager

from fastapi import FastAPI


from api.exceptions import register_exception_handlers

from api.routers import analyze, auth
from database.database import create_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_database()
    yield


app = FastAPI(lifespan=lifespan)
register_exception_handlers(app)


app.include_router(auth.router)
app.include_router(analyze.router)

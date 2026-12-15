from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles



from api.limiter import limiter
from api.exceptions import register_exception_handlers

from api.routers import analyze, auth
from api.templating import BASE_DIR
from database.database import create_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_database()
    yield



app = FastAPI(lifespan=lifespan)
app.state.limiter = limiter
register_exception_handlers(app)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(auth.router)
app.include_router(analyze.router)

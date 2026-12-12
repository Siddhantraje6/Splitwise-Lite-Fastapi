from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings 
from app.core.database import engine

from app.health.router import router as health_router
from app.auth.router import router as auth_router
from app.users.router import router as users_router
from app.groups.router import router as groups_router
from app.expenses.router import router as expenses_router
from app.settlements.router import router as settlements_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup: nothing needed
    yield
    # shutdown: close all pooled connections
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan 
) 

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(groups_router)
app.include_router(expenses_router)
app.include_router(settlements_router)
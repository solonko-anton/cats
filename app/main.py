from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import cats, missions


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="Spy Cat Agency API",
    description="Management application for the Spy Cat Agency (SCA)",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(cats.router)
app.include_router(missions.router)


@app.get("/")
async def root():
    return {"message": "Welcome to Spy Cat Agency API"}

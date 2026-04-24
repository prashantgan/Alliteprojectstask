from fastapi import FastAPI

from app.database import Base, engine
from app.routers import comments, movies

app = FastAPI(title="Movie API")


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


app.include_router(movies.router)
app.include_router(comments.router)


@app.get("/")
async def root():
    return {"message": "Movie API is running!"}

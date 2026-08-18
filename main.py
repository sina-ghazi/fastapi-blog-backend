from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import client
from routers import authors, comments, posts


@asynccontextmanager
async def lifespan(app: FastAPI):
    await client.admin.command("ping")
    yield
    client.close()
app = FastAPI(title="weblog API", lifespan=lifespan)

app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(authors.router)

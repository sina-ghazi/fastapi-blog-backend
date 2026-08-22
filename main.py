import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from database import close_dbs, get_redis, mongo_client
from routers import authors, comments, posts

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/server.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("watchfiles.main").setLevel(logging.WARNING)
logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongo_client.admin.command("ping")

    redis_db = get_redis()
    await redis_db.ping()
    yield
    await close_dbs()
app = FastAPI(title="weblog API", lifespan=lifespan)

@app.middleware("http")
async def add_processing_time(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    end = time.perf_counter()
    timer = end - start
    method = request.method
    request_url = request.url.path
    response_status = response.status_code
    logger.info(f"{method} {request_url}, Status: {response_status} took {timer:.3f}s")
    return response

app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(authors.router)

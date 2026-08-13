from fastapi import FastAPI

from routers import authors, comments, posts

app = FastAPI(title= "weblog API")

app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(authors.router)

from app.quiz.reviews import router as reviews_router
from app.courses import exercises  # noqa: F401
from app.courses import lessons  # noqa: F401
from app.courses.api import router as courses_router
from sqlalchemy.orm.exc import StaleDataError
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.vocabulary.api import router as vocabulary_router
from app.core.config import get_settings
from app.ai.jobs import recover, router as ai_router
from app.db import get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    for db in app.dependency_overrides.get(get_db, get_db)():
        recover(db)
    yield


app = FastAPI(title=get_settings().app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

app.include_router(vocabulary_router)

app.include_router(ai_router)

app.include_router(courses_router)


@app.exception_handler(StaleDataError)
async def stale_data(request, exc):
    return JSONResponse({"detail": "Data changed. Reload and retry."}, status_code=409)


app.include_router(reviews_router)

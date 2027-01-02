from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.vocabulary.api import router as vocabulary_router
from app.core.config import get_settings
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema changes are managed by Alembic. Startup does not mutate the database.
    yield


app = FastAPI(title=get_settings().app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

app.include_router(vocabulary_router)

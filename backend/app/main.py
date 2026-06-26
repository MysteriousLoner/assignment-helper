from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database import engine, Base
from app.routes import auth, profiles, assignments, graph, sections, llm_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Assignment Helper API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(profiles.router, prefix="/api/profiles", tags=["Profiles"])
app.include_router(assignments.router, prefix="/api/assignments", tags=["Assignments"])
app.include_router(graph.router, prefix="/api/graph", tags=["Graph"])
app.include_router(sections.router, prefix="/api/sections", tags=["Sections"])
app.include_router(llm_settings.router, prefix="/api/settings/llm", tags=["LLM Settings"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}

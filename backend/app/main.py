
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models
from app.database import create_tables
from app.routes.intents import router as intents_router
from app.routes.workflows import router as workflows_router
from app.routes.executions import router as executions_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="WebIntentOS API",
    description="Intent-to-execution infrastructure for business applications",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    intents_router,
    prefix="/api/v1"
)
app.include_router(workflows_router, prefix="/api/v1")

app.include_router(executions_router, prefix="/api/v1")

@app.get("/")
def root():
    return {
        "message": "WebIntentOS API is running",
        "version": "0.1.0"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "service": "WebIntentOS"
    }

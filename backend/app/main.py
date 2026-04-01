from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import articles, health, ingest, analyze, user, dashboard
from app.api.routes import stats, compare, edge, workflow
from app.database import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="TruthLens API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(analyze.router)
app.include_router(user.router)
app.include_router(dashboard.router)
app.include_router(articles.router)
app.include_router(ingest.router)
app.include_router(stats.router)
app.include_router(compare.router)
app.include_router(edge.router)
app.include_router(workflow.router)


@app.get("/")
def root():
    return {
        "service": "TruthLens",
        "docs": "/docs",
        "steps": [
            "1. 配置 .env 中的 NEWS_API_KEY 与 DATABASE_URL",
            "2. 启动 SQL Server 并创建库 truthlens",
            "3. POST /api/ingest/newsapi?q=China",
            "4. GET /api/articles",
        ],
    }

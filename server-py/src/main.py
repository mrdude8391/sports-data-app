import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .database import DbSession, engine, init_db

from .exception_handlers import register_exception_handlers

from .api import api_router

from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()
import os

logger = logging.getLogger(__name__)

def parse_origins(raw: str | None) -> list[str]:
    """Turn a comma-separated ALLOWED_ORIGINS value into a clean list.

    Trims spaces, quotes and trailing slashes, and drops empty entries.
    Browsers send the Origin header without a trailing slash, so
    "https://example.com/" would never match.
    """
    if not raw:
        return []
    origins = []
    for item in raw.split(","):
        origin = item.strip().strip("\"'").rstrip("/")
        if origin:
            origins.append(origin)
    return origins


# e.g. ALLOWED_ORIGINS=http://localhost:5173,https://d123abc.cloudfront.net
ALLOWED_ORIGINS = parse_origins(os.getenv("ALLOWED_ORIGINS", "http://localhost:5173"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: engine already created globally
    # uncomment and run below to create tables
    await init_db()
    yield
    # Shutdown: dispose engine to close pool connections
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

## CORS prevents client at a different origin from calling anything at the API url. localhost:5173 != localhost:8000 or in this case with uvicorn http://127.0.0.1:8000/
# we need to specify specific origin URL that is allowed to call from the backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)


@app.get("/")
def root():
    print("Server Started")
    return {"message": "Fast API is running..."}


@app.get("/health")
async def health(db: DbSession):
    """Liveness check that also touches the database.

    Used by the uptime monitor, which also keeps the Supabase free tier
    from pausing the project for inactivity.
    """
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Health check: database unreachable")
        return JSONResponse(
            status_code=503, content={"status": "error", "database": "unreachable"}
        )
    return {"status": "ok", "database": "ok"}


@app.get("/test")
def test():
    # raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token payload")
    print("Test called")
    return {"Test Response Local"}


app.include_router(api_router)

"""
FlagForge FastAPI application entry point.
"""
import asyncio
import json
import logging
from typing import Dict, Set

import redis.asyncio as aioredis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.session import Base, engine
from app.api.routes import auth, projects, flags, analytics, sdk

logger = logging.getLogger(__name__)

# Create all tables (for development; use Alembic in production)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Production-grade feature flag platform with real-time updates, targeting rules, and percentage rollouts.",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
)

# CORS – allow frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Authentication"])
app.include_router(projects.router, prefix=f"{settings.API_V1_STR}", tags=["Projects & Environments"])
app.include_router(flags.router, prefix=f"{settings.API_V1_STR}", tags=["Flags"])
app.include_router(analytics.router, prefix=f"{settings.API_V1_STR}", tags=["Analytics"])
app.include_router(sdk.router, prefix=f"{settings.API_V1_STR}/sdk", tags=["SDK"])


# ─── WebSocket connection manager ─────────────────────────────────────────────

class ConnectionManager:
    """Manages WebSocket connections grouped by environment_id."""

    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, environment_id: str, ws: WebSocket):
        await ws.accept()
        self.connections.setdefault(environment_id, set()).add(ws)

    def disconnect(self, environment_id: str, ws: WebSocket):
        if environment_id in self.connections:
            self.connections[environment_id].discard(ws)

    async def broadcast(self, environment_id: str, message: str):
        dead: Set[WebSocket] = set()
        for ws in list(self.connections.get(environment_id, [])):
            try:
                await ws.send_text(message)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.disconnect(environment_id, ws)


manager = ConnectionManager()


# ─── WebSocket endpoint ────────────────────────────────────────────────────────

@app.websocket("/ws/flags/{environment_id}")
async def flags_ws(
    websocket: WebSocket,
    environment_id: str,
    sdk_key: str = Query(...),
):
    """
    WebSocket endpoint for real-time flag updates.
    Authenticate via ?sdk_key= query param.
    Listens to Redis pub-sub channel `flags:{environment_id}` and forwards updates to clients.
    """
    from app.deps import get_db
    from app import crud
    import uuid

    # Validate SDK key
    db_gen = get_db()
    db = next(db_gen)
    try:
        env = crud.environment.get_by_sdk_key(db, sdk_key=sdk_key)
        if not env or str(env.id) != environment_id:
            await websocket.close(code=4001)
            return
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass

    await manager.connect(environment_id, websocket)

    # Subscribe to Redis pub-sub in a background task
    async def subscribe_redis():
        r = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        pubsub = r.pubsub()
        channel = f"flags:{environment_id}"
        await pubsub.subscribe(channel)
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    await manager.broadcast(environment_id, message["data"])
        except asyncio.CancelledError:
            pass
        finally:
            await pubsub.unsubscribe(channel)
            await r.aclose()

    redis_task = asyncio.create_task(subscribe_redis())

    try:
        while True:
            # Keep connection alive; send pings every 30s
            await asyncio.sleep(30)
            await websocket.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        pass
    finally:
        redis_task.cancel()
        manager.disconnect(environment_id, websocket)


# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
def health():
    """Health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}


@app.get("/", tags=["Root"])
def root():
    """API root."""
    return {"message": "Welcome to FlagForge API", "docs": f"{settings.API_V1_STR}/docs"}
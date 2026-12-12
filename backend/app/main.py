from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from redis import Redis
from sqlalchemy import text
from app.core.config import get_settings
from app.core.database import engine
from app.routers import auth, finance, markets, reports, settlements, stalls, trade

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.2.0", description="Wholesale market operations platform", openapi_url=f"{settings.api_v1_prefix}/openapi.json")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
)
app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(markets.router, prefix=settings.api_v1_prefix)
app.include_router(stalls.router, prefix=settings.api_v1_prefix)
app.include_router(trade.router, prefix=settings.api_v1_prefix)
app.include_router(finance.router, prefix=settings.api_v1_prefix)
app.include_router(reports.router, prefix=settings.api_v1_prefix)
app.include_router(settlements.router, prefix=settings.api_v1_prefix)

@app.get("/health/live", tags=["health"])
def liveness() -> dict[str, str]:
    return {"status": "alive"}

@app.get("/health/ready", tags=["health"])
def readiness() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        redis_client = Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)
        redis_client.ping()
        redis_client.close()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Required dependencies are unavailable") from exc
    return {"status": "ready", "dependencies": "database,redis"}

@app.get(f"{settings.api_v1_prefix}/health", tags=["health"])
def api_health() -> dict[str, str]:
    return {"status": "ok", "service": "bazarnet-api"}

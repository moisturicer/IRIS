"""IRIS AI Gateway (ADR-014, ADR-017).

Two of ADR-014's preconditions hold here as absences: no CORS, because Django
is the only client and a browser never is; and no request served without the
shared service secret, because the gateway holds a provider key.
"""

import hmac

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ai.infrastructure.settings import settings

app = FastAPI(
    title="IRIS AI Gateway",
    description="FastAPI async gateway for LLM and Vector Search in IRIS",
    version="1.0.0",
)

#: Paths served without the service secret. Compose needs the health check before any
#: secret is exchanged. `/` is left out: it would name the service to anyone on the network.
PUBLIC_PATHS = frozenset({"/health"})

SERVICE_HEADER = "x-iris-service-secret"


@app.middleware("http")
async def require_service_secret(request: Request, call_next):
    """Reject any request that does not present the shared service secret.

    An unset secret fails closed: serving everything would look healthy (ADR-014).
    """
    if request.url.path in PUBLIC_PATHS:
        return await call_next(request)

    expected = settings.SERVICE_SECRET
    if not expected:
        return JSONResponse(
            status_code=503,
            content={"detail": "Gateway is not configured with a service secret."},
        )

    presented = request.headers.get(SERVICE_HEADER, "")
    if not presented or not hmac.compare_digest(presented, expected):
        return JSONResponse(status_code=401, content={"detail": "Unauthorized."})

    return await call_next(request)


@app.get("/health")
async def health_check():
    """Healthcheck endpoint for Docker Compose. Unauthenticated by design."""
    return {"status": "healthy", "service": "ai-gateway"}


@app.get("/")
async def root():
    return {"message": "Welcome to IRIS AI Gateway"}


from ai.api.chat import router as chat_router  # noqa: E402  (router import after app)

from ai.api.runs import router as runs_router  # noqa: E402

app.include_router(chat_router, prefix="/api/v1/ai", tags=["ai"])
app.include_router(runs_router, prefix="/api/v1/ai", tags=["runs"])

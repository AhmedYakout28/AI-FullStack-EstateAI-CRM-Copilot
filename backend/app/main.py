from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from uuid import uuid4

from app.api import (
    auth,
    agents,
    analytics,
    product,
    conversations,
    copilot,
    dashboard,
    demo,
    leads,
    locations,
    pipeline,
    properties,
    tasks,
    workspace,
    automation,
    commercial,
    users,
    onboarding,
    deals,
)
from app.core.config import get_settings
from app.core.security import authenticate_request, reset_current_user, set_current_user, set_request_id, reset_request_id
from app.db.database import SessionLocal
from app.models.user import User
from app.models.organization import Organization

settings = get_settings()
settings.validate_for_environment()

app = FastAPI(
    title="EstateAI API",
    description="AI-powered resale real estate CRM — Alexandria resale",
    version="1.0.0",
    docs_url=None if settings.ENVIRONMENT.lower() == "production" else "/docs",
    redoc_url=None if settings.ENVIRONMENT.lower() == "production" else "/redoc",
    openapi_url=None if settings.ENVIRONMENT.lower() == "production" else "/openapi.json",
)


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    request_id = request.headers.get("X-Request-ID") or uuid4().hex
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": f"HTTP_{exc.status_code}", "message": str(exc.detail)}, "request_id": request_id}, headers={"X-Request-ID": request_id})

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    request_id = request.headers.get("X-Request-ID") or uuid4().hex
    return JSONResponse(status_code=422, content={"error": {"code": "VALIDATION_ERROR", "message": "Request validation failed", "fields": exc.errors()}, "request_id": request_id}, headers={"X-Request-ID": request_id})


@app.middleware("http")
async def security_headers_and_access(request, call_next):
    public_paths = {"/", "/health", "/readiness", "/api/auth/login", "/api/auth/register"}
    request_id = request.headers.get("X-Request-ID") or uuid4().hex
    token = None
    request_id_token = set_request_id(request_id)
    if request.method != "OPTIONS" and request.url.path not in public_paths and not request.url.path.startswith("/docs") and not request.url.path.startswith("/redoc"):
        try:
            user = authenticate_request(request)
            # Claims are only a credential carrier. Authorization-critical state is
            # read from the database so deactivation, org changes, and session revocation
            # take effect immediately instead of waiting for token expiry.
            with SessionLocal() as auth_db:
                db_user = auth_db.scalar(
                    select(User).where(User.id == user.id, User.is_active.is_(True))
                )
                if db_user is None or db_user.session_version != user.session_version:
                    raise HTTPException(status_code=401, detail="Session has been revoked")
                org = auth_db.get(Organization, db_user.organization_id)
                if org is None or not org.is_active or db_user.organization_id != user.organization_id:
                    raise HTTPException(status_code=401, detail="Organization is inactive")
                user = type(user)(
                    db_user.id, db_user.organization_id, db_user.email, db_user.full_name,
                    db_user.role, db_user.agent_id, db_user.session_version
                )
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                origin = request.headers.get("Origin")
                allowed = {o.strip().rstrip("/") for o in settings.CORS_ALLOWED_ORIGINS.split(",") if o.strip()}
                if origin and origin.rstrip("/") not in allowed:
                    raise HTTPException(status_code=403, detail="Origin is not allowed")
            token = set_current_user(user)
        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail, "request_id": request_id},
                headers={"X-Request-ID": request_id},
            )
    try:
        response = await call_next(request)
    finally:
        if token is not None:
            reset_current_user(token)
        reset_request_id(request_id_token)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'"
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else response.headers.get("Cache-Control", "")
    if settings.ENVIRONMENT.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in settings.CORS_ALLOWED_ORIGINS.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(leads.router)
app.include_router(properties.router)
app.include_router(tasks.router)
app.include_router(pipeline.router)
app.include_router(locations.router)
app.include_router(agents.router)
app.include_router(dashboard.router)
app.include_router(conversations.router)
app.include_router(copilot.router)
app.include_router(demo.router)
app.include_router(analytics.router)
app.include_router(product.router)
app.include_router(workspace.router)
app.include_router(automation.router)
app.include_router(commercial.router)
app.include_router(users.router)
app.include_router(onboarding.router)
app.include_router(deals.router)


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "demo_mode": settings.ENABLE_DEMO_ADMIN,
        "scope": "Alexandria resale residential only",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/readiness")
def readiness():
    from app.db.database import engine

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "unavailable"},
        )
    return {"status": "ready", "database": "ok"}

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import logging
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import AsyncSessionLocal, dispose_database_engine
from app.infrastructure.redis import close_redis_client, get_redis_client
from app.modules.permissions.catalog import (
    backfill_existing_memberships,
    seed_permissions_and_templates,
)

settings = get_settings()
configure_logging(debug=settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage startup and graceful shutdown of infrastructure resources."""
    get_redis_client()
    try:
        async with AsyncSessionLocal() as db:
            perms = await seed_permissions_and_templates(db)
            await backfill_existing_memberships(db, perms)
            await db.commit()
    except Exception:
        logger.exception("Failed to seed permissions and templates during startup")
    try:
        yield
    finally:
        await close_redis_client()
        await dispose_database_engine()


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    is_prod = settings.APP_ENV.lower() == "production"
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        version=settings.APP_VERSION,
        debug=False if is_prod else settings.DEBUG,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response

    app.add_middleware(GZipMiddleware, minimum_size=1000)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(settings.csrf_allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Requested-With", "Accept", "Origin"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        sanitized_errors = []
        for err in exc.errors():
            err_copy = dict(err)
            loc_str = ".".join(str(part).lower() for part in err_copy.get("loc", ()))
            if any(k in loc_str for k in ("password", "token", "secret")):
                err_copy.pop("input", None)
            sanitized_errors.append(err_copy)
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Validation error",
                "errors": jsonable_encoder(
                    sanitized_errors,
                    custom_encoder={Exception: str},
                ),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception while processing %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    app.include_router(api_router, prefix="/api/v1")

    return app


app = create_application()

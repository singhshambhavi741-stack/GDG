from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import secrets

from fastapi import Depends, FastAPI, HTTPException, Request, Security, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from .database import Base, engine, get_db
from .models import Registration, TeamApplication
from .schemas import (
    RegistrationAdminItem,
    RegistrationCreate,
    RegistrationResponse,
    TeamApplicationAdminItem,
    TeamApplicationCreate,
    TeamApplicationResponse,
)
from .security import (
    SecurityHeadersAndBodyLimitMiddleware,
    SlidingWindowRateLimiter,
    get_client_ip,
    parse_allowed_origins,
)

logger = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "GDG_on_Campus_GHRCEM"
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

RATE_LIMITED_PATHS = {"/api/register", "/api/join-team"}
rate_limiter = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5")),
    window_seconds=int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60")),
)
MAX_REQUEST_BODY_BYTES = int(os.getenv("MAX_REQUEST_BODY_BYTES", str(16 * 1024)))


def require_admin_api_key(
    provided_key: str | None = Security(api_key_header),
) -> None:
    """Validate X-API-Key against ADMIN_API_KEY using constant-time comparison."""
    expected_key = os.getenv("ADMIN_API_KEY")
    if not expected_key or not provided_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized.",
        )
    if not secrets.compare_digest(
        provided_key.encode("utf-8"), expected_key.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized.",
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="GDG on Campus GHRCEM API",
    version="1.0.0",
    debug=False,
    lifespan=lifespan,
)


@app.middleware("http")
async def rate_limit_post_endpoints(request: Request, call_next):
    if request.method == "POST" and request.url.path in RATE_LIMITED_PATHS:
        allowed, retry_after = rate_limiter.check(
            get_client_ip(request), request.url.path
        )
        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Too many requests. Please try again later."},
                headers={"Retry-After": str(retry_after)},
            )
    return await call_next(request)


allowed_origins = parse_allowed_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.add_middleware(
    SecurityHeadersAndBodyLimitMiddleware,
    max_body_bytes=MAX_REQUEST_BODY_BYTES,
)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    _: Request, exc: StarletteHTTPException
) -> JSONResponse:
    if exc.status_code >= 500:
        logger.error("HTTP %s error: %s", exc.status_code, exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": "Internal server error."},
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(
    _: Request, exc: SQLAlchemyError
) -> JSONResponse:
    logger.exception("Database error occurred: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error."},
    )


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/api/register",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_member(
    payload: RegistrationCreate,
    db: Session = Depends(get_db),
) -> RegistrationResponse:
    if payload.website:
        return RegistrationResponse(
            id=0,
            fullname=payload.fullname,
            email=payload.email,
            department=payload.department,
            year=payload.year,
            interests=list(payload.interests),
            created_at=datetime.now(timezone.utc),
        )

    existing = db.scalar(
        select(Registration).where(Registration.email == payload.email)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A registration with this email already exists.",
        )

    record = Registration(
        fullname=payload.fullname,
        email=payload.email,
        phone=payload.phone,
        department=payload.department,
        year=payload.year,
        interests=list(payload.interests),
        reason=payload.reason,
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A registration with this email already exists.",
        ) from exc
    db.refresh(record)
    return RegistrationResponse.model_validate(record)


@app.post(
    "/api/join-team",
    response_model=TeamApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def join_team(
    payload: TeamApplicationCreate,
    db: Session = Depends(get_db),
) -> TeamApplicationResponse:
    if payload.website:
        return TeamApplicationResponse(
            id=0,
            name=payload.name,
            email=payload.email,
            year=payload.year,
            domain=payload.domain,
            created_at=datetime.now(timezone.utc),
        )

    existing = db.scalar(
        select(TeamApplication).where(TeamApplication.email == payload.email)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A team application with this email already exists.",
        )

    record = TeamApplication(
        name=payload.name,
        email=payload.email,
        year=payload.year,
        domain=payload.domain,
        reason=payload.reason,
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A team application with this email already exists.",
        ) from exc
    db.refresh(record)
    return TeamApplicationResponse.model_validate(record)


@app.get(
    "/api/admin/registrations",
    response_model=list[RegistrationAdminItem],
    dependencies=[Depends(require_admin_api_key)],
)
def list_registrations(
    db: Session = Depends(get_db),
) -> list[RegistrationAdminItem]:
    rows = db.scalars(
        select(Registration).order_by(Registration.created_at.desc(), Registration.id.desc())
    ).all()
    return [RegistrationAdminItem.model_validate(row) for row in rows]


@app.get(
    "/api/admin/team-applications",
    response_model=list[TeamApplicationAdminItem],
    dependencies=[Depends(require_admin_api_key)],
)
def list_team_applications(
    db: Session = Depends(get_db),
) -> list[TeamApplicationAdminItem]:
    rows = db.scalars(
        select(TeamApplication).order_by(
            TeamApplication.created_at.desc(), TeamApplication.id.desc()
        )
    ).all()
    return [TeamApplicationAdminItem.model_validate(row) for row in rows]


if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

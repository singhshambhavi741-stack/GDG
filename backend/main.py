from contextlib import asynccontextmanager
import os
from pathlib import Path
import secrets

from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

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

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "GDG_on_Campus_GHRCEM"
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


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
    lifespan=lifespan,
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

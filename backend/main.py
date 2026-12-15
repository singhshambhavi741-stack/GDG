from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Registration, TeamApplication
from .schemas import (
    RegistrationCreate,
    RegistrationResponse,
    TeamApplicationCreate,
    TeamApplicationResponse,
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "GDG_on_Campus_GHRCEM"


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


if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

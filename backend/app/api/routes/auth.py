"""
Authentication routes.
"""
import uuid
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import crud
from app.core import security
from app.core.config import settings
from app.db import models, schemas
from app.deps import get_db, get_current_active_user

router = APIRouter()


@router.post("/register", response_model=schemas.User, status_code=201)
def register(
    *,
    db: Session = Depends(get_db),
    user_in: schemas.UserCreate,
) -> Any:
    """
    Register a new user. If no organisation_id is provided, a new organisation
    is created using organisation_name and organisation_slug.
    """
    existing = crud.user.get_by_email(db, email=user_in.email)
    if existing:
        raise HTTPException(status_code=400, detail="A user with this email already exists.")

    # If no org provided, create one
    org_id = user_in.organisation_id
    if not org_id:
        if not user_in.organisation_name or not user_in.organisation_slug:
            raise HTTPException(
                status_code=400,
                detail="Provide organisation_id OR organisation_name + organisation_slug to create a new one.",
            )
        existing_org = crud.organisation.get_by_slug(db, slug=user_in.organisation_slug)
        if existing_org:
            raise HTTPException(status_code=400, detail="Organisation slug already taken.")
        org = crud.organisation.create(
            db,
            obj_in=schemas.OrganisationCreate(
                name=user_in.organisation_name,
                slug=user_in.organisation_slug,
            ),
        )
        org_id = org.id

    hashed_pw = security.get_password_hash(user_in.password)
    db_user = models.User(
        id=uuid.uuid4(),
        email=user_in.email,
        hashed_password=hashed_pw,
        role=models.UserRole(user_in.role),
        organisation_id=org_id,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return {
        "id": db_user.id,
        "email": db_user.email,
        "role": db_user.role.value,
        "organisation_id": db_user.organisation_id,
        "created_at": db_user.created_at,
    }


@router.post("/login", response_model=schemas.Token)
def login(
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Any:
    """Login with email + password, returns JWT access + refresh tokens."""
    user = crud.user.get_by_email(db, email=form_data.username)
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = security.create_access_token(
        subject=str(user.id),
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    refresh_token = security.create_refresh_token(
        subject=str(user.id),
        expires_delta=timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}


@router.post("/refresh", response_model=schemas.Token)
def refresh_token(
    *,
    db: Session = Depends(get_db),
    refresh_token_str: str,
) -> Any:
    """Exchange a refresh token for a new access + refresh token pair."""
    from jose import JWTError
    try:
        payload = security.decode_token(refresh_token_str)
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        user = db.query(models.User).filter(models.User.id == uuid.UUID(user_id)).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    access_token = security.create_access_token(subject=str(user.id))
    new_refresh = security.create_refresh_token(subject=str(user.id))
    return {"access_token": access_token, "refresh_token": new_refresh, "token_type": "bearer"}


@router.post("/logout", response_model=schemas.Msg)
def logout() -> Any:
    """Logout (client should discard its tokens)."""
    return {"msg": "Successfully logged out"}


@router.get("/me", response_model=schemas.User)
def read_me(current_user: models.User = Depends(get_current_active_user)) -> Any:
    """Get the currently authenticated user."""
    return {
    "id": current_user.id,
    "email": current_user.email,
    "role": current_user.role.value,
    "organisation_id": current_user.organisation_id,
    "created_at": current_user.created_at,
}
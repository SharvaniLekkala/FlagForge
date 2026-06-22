from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.core import security
from app.deps import get_db, get_current_active_superuser

router = APIRouter()


@router.get("/", response_model=List[schemas.User])
def read_users(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    users = crud.user.get_multi(db, skip=skip, limit=limit)
    return users


@router.post("/", response_model=schemas.User)
def create_user(
    *,
    db: Session = Depends(get_db),
    user_in: schemas.UserCreate,
) -> Any:
    user = crud.user.get_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists in the system.",
        )
    hashed_password = security.get_password_hash(user_in.password)
    user_in.hashed_password = hashed_password
    user = crud.user.create(db, obj_in=user_in)
    return user


@router.put("/{id}", response_model=schemas.User)
def update_user(
    *,
    db: Session = Depends(get_db),
    id: int,
    user_in: schemas.UserUpdate,
) -> Any:
    user = crud.user.get(db, id=id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    update_data = user_in.dict(exclude_unset=True)
    if "password" in update_data:
        hashed_password = security.get_password_hash(user_in.pop("password"))
        update_data["hashed_password"] = hashed_password
    user = crud.user.update(db, db_obj=user, obj_in=update_data)
    return user


@router.get("/{id}", response_model=schemas.User)
def read_user(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    user = crud.user.get(db, id=id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    return user


@router.delete("/{id}", response_model=schemas.User)
def delete_user(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    user = crud.user.get(db, id=id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    user = crud.user.remove(db, id=id)
    return user
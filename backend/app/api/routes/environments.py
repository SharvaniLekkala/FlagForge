from typing import Any, List
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.deps import get_db, get_current_active_superuser

router = APIRouter()


@router.get("/", response_model=List[schemas.Environment])
def read_environments(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    environments = crud.environment.get_multi(db, skip=skip, limit=limit)
    return environments


@router.post("/", response_model=schemas.Environment)
def create_environment(
    *,
    db: Session = Depends(get_db),
    environment_in: schemas.EnvironmentCreate,
) -> Any:
    environment = crud.environment.get_by_sdk_key(db, sdk_key=environment_in.sdk_key)
    if environment:
        raise HTTPException(
            status_code=400,
            detail="An environment with this SDK key already exists.",
        )
    environment = crud.environment.create(db, obj_in=environment_in)
    return environment


@router.put("/{id}", response_model=schemas.Environment)
def update_environment(
    *,
    db: Session = Depends(get_db),
    id: int,
    environment_in: schemas.EnvironmentUpdate,
) -> Any:
    environment = crud.environment.get(db, id=id)
    if not environment:
        raise HTTPException(
            status_code=404,
            detail="Environment not found",
        )
    environment = crud.environment.update(db, db_obj=environment, obj_in=environment_in)
    return environment


@router.get("/{id}", response_model=schemas.Environment)
def read_environment(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    environment = crud.environment.get(db, id=id)
    if not environment:
        raise HTTPException(
            status_code=404,
            detail="Environment not found",
        )
    return environment


@router.delete("/{id}", response_model=schemas.Environment)
def delete_environment(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    environment = crud.environment.get(db, id=id)
    if not environment:
        raise HTTPException(
            status_code=404,
            detail="Environment not found",
        )
    environment = crud.environment.remove(db, id=id)
    return environment


@router.post("/{id}/rotate-key", response_model=schemas.Environment)
def rotate_environment_sdk_key(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    environment = crud.environment.get(db, id=id)
    if not environment:
        raise HTTPException(
            status_code=404,
            detail="Environment not found",
        )
    environment.sdk_key = uuid.uuid4()
    db.add(environment)
    db.commit()
    db.refresh(environment)
    return environment
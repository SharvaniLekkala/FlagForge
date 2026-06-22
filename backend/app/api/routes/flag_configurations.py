from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.deps import get_db, get_current_active_superuser
from app.workers.tasks import invalidate_cache

router = APIRouter()


@router.get("/", response_model=List[schemas.FlagConfiguration])
def read_flag_configurations(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    flag_configurations = crud.flag_configuration.get_multi(db, skip=skip, limit=limit)
    return flag_configurations


@router.post("/", response_model=schemas.FlagConfiguration)
def create_flag_configuration(
    *,
    db: Session = Depends(get_db),
    flag_configuration_in: schemas.FlagConfigurationCreate,
) -> Any:
    flag_configuration = crud.flag_configuration.create(db, obj_in=flag_configuration_in)
    # Invalidate cache for the environment associated with this flag configuration
    environment = crud.environment.get(db, id=flag_configuration.environment_id)
    if environment:
        invalidate_cache.delay(str(environment.sdk_key))
    return flag_configuration


@router.put("/{id}", response_model=schemas.FlagConfiguration)
def update_flag_configuration(
    *,
    db: Session = Depends(get_db),
    id: int,
    flag_configuration_in: schemas.FlagConfigurationUpdate,
) -> Any:
    flag_configuration = crud.flag_configuration.get(db, id=id)
    if not flag_configuration:
        raise HTTPException(
            status_code=404,
            detail="Flag configuration not found",
        )
    flag_configuration = crud.flag_configuration.update(
        db, db_obj=flag_configuration, obj_in=flag_configuration_in
    )
    # Invalidate cache for the environment associated with this flag configuration
    environment = crud.environment.get(db, id=flag_configuration.environment_id)
    if environment:
        invalidate_cache.delay(str(environment.sdk_key))
    return flag_configuration


@router.get("/{id}", response_model=schemas.FlagConfiguration)
def read_flag_configuration(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    flag_configuration = crud.flag_configuration.get(db, id=id)
    if not flag_configuration:
        raise HTTPException(
            status_code=404,
            detail="Flag configuration not found",
        )
    return flag_configuration


@router.delete("/{id}", response_model=schemas.FlagConfiguration)
def delete_flag_configuration(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    flag_configuration = crud.flag_configuration.get(db, id=id)
    if not flag_configuration:
        raise HTTPException(
            status_code=404,
            detail="Flag configuration not found",
        )
    # Get the environment before deleting to invalidate cache
    environment = crud.environment.get(db, id=flag_configuration.environment_id)
    flag_configuration = crud.flag_configuration.remove(db, id=id)
    if environment:
        invalidate_cache.delay(str(environment.sdk_key))
    return flag_configuration
"""
Flags routes.
"""
import uuid
from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.db import schemas, models
from app.deps import get_db, get_current_active_user

router = APIRouter()


def _assert_project_access(db: Session, project_id: uuid.UUID, current_user: models.User) -> models.Project:
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/projects/{project_id}/flags", response_model=List[schemas.Flag])
def list_flags(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """List all flags for a project."""
    _assert_project_access(db, project_id, current_user)
    return crud.flag.get_multi_by_project(db, project_id=project_id)


@router.post("/projects/{project_id}/flags", response_model=schemas.Flag, status_code=201)
def create_flag(
    project_id: uuid.UUID,
    flag_in: schemas.FlagCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """Create a new flag in a project."""
    _assert_project_access(db, project_id, current_user)
    existing = crud.flag.get_by_key_and_project(db, key=flag_in.key, project_id=project_id)
    if existing:
        raise HTTPException(status_code=400, detail="A flag with this key already exists in the project.")
    flag_in.project_id = project_id

    # Create the flag
    flag = crud.flag.create(db, obj_in=flag_in)

    # Auto-create a FlagConfiguration for every environment in the project
    environments = crud.environment.get_multi_by_project(db, project_id=project_id)
    for env in environments:
        config = models.FlagConfiguration(
            flag_id=flag.id,
            environment_id=env.id,
            enabled=False,
            default_value=False,
            targeting_rules=[],
        )
        db.add(config)
    db.commit()
    return flag


@router.get("/projects/{project_id}/flags/{flag_id}", response_model=schemas.Flag)
def get_flag(
    project_id: uuid.UUID,
    flag_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    _assert_project_access(db, project_id, current_user)
    flag = crud.flag.get(db, id=flag_id)
    if not flag or flag.project_id != project_id:
        raise HTTPException(status_code=404, detail="Flag not found")
    return flag


@router.put("/projects/{project_id}/flags/{flag_id}", response_model=schemas.Flag)
def update_flag(
    project_id: uuid.UUID,
    flag_id: uuid.UUID,
    flag_in: schemas.FlagUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    _assert_project_access(db, project_id, current_user)
    flag = crud.flag.get(db, id=flag_id)
    if not flag or flag.project_id != project_id:
        raise HTTPException(status_code=404, detail="Flag not found")
    return crud.flag.update(db, db_obj=flag, obj_in=flag_in)


@router.delete("/projects/{project_id}/flags/{flag_id}", response_model=schemas.Flag)
def delete_flag(
    project_id: uuid.UUID,
    flag_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    _assert_project_access(db, project_id, current_user)
    flag = crud.flag.get(db, id=flag_id)
    if not flag or flag.project_id != project_id:
        raise HTTPException(status_code=404, detail="Flag not found")
    return crud.flag.remove(db, id=flag_id)


@router.get("/projects/{project_id}/flags/{flag_id}/environments/{env_id}", response_model=schemas.FlagConfiguration)
def get_flag_config(
    project_id: uuid.UUID,
    flag_id: uuid.UUID,
    env_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """Get the flag configuration for a specific environment."""
    _assert_project_access(db, project_id, current_user)
    config = crud.flag_configuration.get_by_flag_and_env(db, flag_id=flag_id, environment_id=env_id)
    if not config:
        raise HTTPException(status_code=404, detail="Flag configuration not found")
    return config


@router.put("/projects/{project_id}/flags/{flag_id}/environments/{env_id}", response_model=schemas.FlagConfiguration)
def update_flag_config(
    project_id: uuid.UUID,
    flag_id: uuid.UUID,
    env_id: uuid.UUID,
    config_in: schemas.FlagConfigurationUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """Update the flag configuration for a specific environment."""
    _assert_project_access(db, project_id, current_user)
    config = crud.flag_configuration.get_by_flag_and_env(db, flag_id=flag_id, environment_id=env_id)
    if not config:
        raise HTTPException(status_code=404, detail="Flag configuration not found")

    updated = crud.flag_configuration.update(db, db_obj=config, obj_in=config_in)

    # Trigger cache invalidation
    env = crud.environment.get(db, id=env_id)
    flag = crud.flag.get(db, id=flag_id)
    if env and flag:
        try:
            from app.workers.tasks import invalidate_cache
            invalidate_cache.delay(
                sdk_key=str(env.sdk_key),
                flag_key=flag.key,
                environment_id=str(env_id),
            )
        except Exception:
            pass

    return updated


@router.post("/projects/{project_id}/flags/{flag_id}/environments/{env_id}/toggle", response_model=schemas.FlagConfiguration)
def toggle_flag(
    project_id: uuid.UUID,
    flag_id: uuid.UUID,
    env_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """Quick enable/disable toggle for a flag in a specific environment."""
    _assert_project_access(db, project_id, current_user)
    config = crud.flag_configuration.get_by_flag_and_env(db, flag_id=flag_id, environment_id=env_id)
    if not config:
        raise HTTPException(status_code=404, detail="Flag configuration not found")

    config.enabled = not config.enabled
    config.updated_by = current_user.id
    db.commit()
    db.refresh(config)

    # Trigger cache invalidation
    env = crud.environment.get(db, id=env_id)
    flag = crud.flag.get(db, id=flag_id)
    if env and flag:
        try:
            from app.workers.tasks import invalidate_cache
            invalidate_cache.delay(
                sdk_key=str(env.sdk_key),
                flag_key=flag.key,
                environment_id=str(env_id),
            )
        except Exception:
            pass

    return config
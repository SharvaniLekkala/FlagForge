"""
Projects routes.
"""
import uuid
from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.db import schemas
from app.deps import get_db, get_current_active_user
from app.db import models

router = APIRouter()


@router.get("/", response_model=List[schemas.Project])
def list_projects(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """List all projects for the current user's organisation."""
    return crud.project.get_multi_by_organisation(db, organisation_id=current_user.organisation_id)


@router.post("/", response_model=schemas.Project, status_code=201)
def create_project(
    *,
    db: Session = Depends(get_db),
    project_in: schemas.ProjectCreate,
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """Create a new project in the current user's organisation."""
    existing = crud.project.get_by_key_and_organisation(
        db, key=project_in.key, organisation_id=current_user.organisation_id
    )
    if existing:
        raise HTTPException(status_code=400, detail="A project with this key already exists in your organisation.")
    project_in.organisation_id = current_user.organisation_id
    return crud.project.create(db, obj_in=project_in)


@router.get("/{project_id}", response_model=schemas.Project)
def get_project(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=schemas.Project)
def update_project(
    project_id: uuid.UUID,
    project_in: schemas.ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")
    return crud.project.update(db, db_obj=project, obj_in=project_in)


@router.delete("/{project_id}", response_model=schemas.Project)
def delete_project(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")
    return crud.project.remove(db, id=project_id)


@router.get("/{project_id}/environments", response_model=List[schemas.Environment])
def list_environments(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")
    return crud.environment.get_multi_by_project(db, project_id=project_id)


@router.post("/{project_id}/environments", response_model=schemas.Environment, status_code=201)
def create_environment(
    project_id: uuid.UUID,
    env_in: schemas.EnvironmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")
    env_in.project_id = project_id
    return crud.environment.create(db, obj_in=env_in)


@router.post("/{project_id}/environments/{env_id}/rotate-key", response_model=schemas.Environment)
def rotate_sdk_key(
    project_id: uuid.UUID,
    env_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
) -> Any:
    """Generate a new SDK key for the environment."""
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")
    env = crud.environment.get(db, id=env_id)
    if not env or env.project_id != project_id:
        raise HTTPException(status_code=404, detail="Environment not found")
    env.sdk_key = uuid.uuid4()
    db.commit()
    db.refresh(env)
    return env
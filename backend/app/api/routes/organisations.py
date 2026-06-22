from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.deps import get_db, get_current_active_superuser

router = APIRouter()


@router.get("/", response_model=List[schemas.Organisation])
def read_organisations(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    organisations = crud.organisation.get_multi(db, skip=skip, limit=limit)
    return organisations


@router.post("/", response_model=schemas.Organisation)
def create_organisation(
    *,
    db: Session = Depends(get_db),
    organisation_in: schemas.OrganisationCreate,
) -> Any:
    organisation = crud.organisation.get_by_slug(db, slug=organisation_in.slug)
    if organisation:
        raise HTTPException(
            status_code=400,
            detail="An organisation with this slug already exists.",
        )
    organisation = crud.organisation.create(db, obj_in=organisation_in)
    return organisation


@router.put("/{id}", response_model=schemas.Organisation)
def update_organisation(
    *,
    db: Session = Depends(get_db),
    id: int,
    organisation_in: schemas.OrganisationUpdate,
) -> Any:
    organisation = crud.organisation.get(db, id=id)
    if not organisation:
        raise HTTPException(
            status_code=404,
            detail="Organisation not found",
        )
    organisation = crud.organisation.update(db, db_obj=organisation, obj_in=organisation_in)
    return organisation


@router.get("/{id}", response_model=schemas.Organisation)
def read_organisation(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    organisation = crud.organisation.get(db, id=id)
    if not organisation:
        raise HTTPException(
            status_code=404,
            detail="Organisation not found",
        )
    return organisation


@router.delete("/{id}", response_model=schemas.Organisation)
def delete_organisation(
    *,
    db: Session = Depends(get_db),
    id: int,
) -> Any:
    organisation = crud.organisation.get(db, id=id)
    if not organisation:
        raise HTTPException(
            status_code=404,
            detail="Organisation not found",
        )
    organisation = crud.organisation.remove(db, id=id)
    return organisation
"""
CRUD helpers for FlagForge.
"""
import uuid
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import (
    OrganisationCreate, OrganisationUpdate,
    ProjectCreate, ProjectUpdate,
    EnvironmentCreate, EnvironmentUpdate,
    FlagCreate, FlagUpdate,
    FlagConfigurationCreate, FlagConfigurationUpdate,
    UserCreate, UserUpdate,
)

ModelType = TypeVar("ModelType", bound=models.Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class CRUDBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get(self, db: Session, id: Any) -> Optional[ModelType]:
        return db.query(self.model).filter(self.model.id == id).first()

    def get_multi(self, db: Session, *, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return db.query(self.model).offset(skip).limit(limit).all()

    def create(self, db: Session, *, obj_in: CreateSchemaType) -> ModelType:
        obj_in_data = obj_in.dict(exclude_none=False)
        # Remove password field if present; caller should hash first
        obj_in_data.pop("password", None)
        obj_in_data.pop("organisation_name", None)
        obj_in_data.pop("organisation_slug", None)
        db_obj = self.model(**obj_in_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, *, db_obj: ModelType, obj_in: Union[UpdateSchemaType, Dict[str, Any]]) -> ModelType:
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.dict(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def remove(self, db: Session, *, id: Any) -> ModelType:
        obj = db.query(self.model).filter(self.model.id == id).first()
        db.delete(obj)
        db.commit()
        return obj


class CRUDOrganisation(CRUDBase[models.Organisation, OrganisationCreate, OrganisationUpdate]):
    def get_by_slug(self, db: Session, slug: str) -> Optional[models.Organisation]:
        return db.query(models.Organisation).filter(models.Organisation.slug == slug).first()


class CRUDProject(CRUDBase[models.Project, ProjectCreate, ProjectUpdate]):
    def get_by_key_and_organisation(self, db: Session, *, key: str, organisation_id: uuid.UUID) -> Optional[models.Project]:
        return (
            db.query(models.Project)
            .filter(models.Project.key == key, models.Project.organisation_id == organisation_id)
            .first()
        )

    def get_multi_by_organisation(self, db: Session, *, organisation_id: uuid.UUID, skip: int = 0, limit: int = 100) -> List[models.Project]:
        return (
            db.query(models.Project)
            .filter(models.Project.organisation_id == organisation_id)
            .offset(skip)
            .limit(limit)
            .all()
        )


class CRUDEnvironment(CRUDBase[models.Environment, EnvironmentCreate, EnvironmentUpdate]):
    def get_by_sdk_key(self, db: Session, sdk_key: str) -> Optional[models.Environment]:
        try:
            key_uuid = uuid.UUID(sdk_key)
        except ValueError:
            return None
        return db.query(models.Environment).filter(models.Environment.sdk_key == key_uuid).first()

    def get_multi_by_project(self, db: Session, *, project_id: uuid.UUID) -> List[models.Environment]:
        return db.query(models.Environment).filter(models.Environment.project_id == project_id).all()


class CRUDFlag(CRUDBase[models.Flag, FlagCreate, FlagUpdate]):
    def get_by_key_and_project(self, db: Session, *, key: str, project_id: uuid.UUID) -> Optional[models.Flag]:
        return (
            db.query(models.Flag)
            .filter(models.Flag.key == key, models.Flag.project_id == project_id)
            .first()
        )

    def get_multi_by_project(self, db: Session, *, project_id: uuid.UUID, skip: int = 0, limit: int = 100) -> List[models.Flag]:
        return (
            db.query(models.Flag)
            .filter(models.Flag.project_id == project_id, models.Flag.archived_at.is_(None))
            .offset(skip)
            .limit(limit)
            .all()
        )


class CRUDFlagConfiguration(CRUDBase[models.FlagConfiguration, FlagConfigurationCreate, FlagConfigurationUpdate]):
    def get_by_flag_and_env(self, db: Session, *, flag_id: uuid.UUID, environment_id: uuid.UUID) -> Optional[models.FlagConfiguration]:
        return (
            db.query(models.FlagConfiguration)
            .filter(
                models.FlagConfiguration.flag_id == flag_id,
                models.FlagConfiguration.environment_id == environment_id,
            )
            .first()
        )


class CRUDUser(CRUDBase[models.User, UserCreate, UserUpdate]):
    def get_by_email(self, db: Session, email: str) -> Optional[models.User]:
        return db.query(models.User).filter(models.User.email == email).first()


# Singleton instances
organisation = CRUDOrganisation(models.Organisation)
project = CRUDProject(models.Project)
environment = CRUDEnvironment(models.Environment)
flag = CRUDFlag(models.Flag)
flag_configuration = CRUDFlagConfiguration(models.FlagConfiguration)
user = CRUDUser(models.User)
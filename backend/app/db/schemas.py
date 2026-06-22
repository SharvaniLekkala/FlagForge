"""
Pydantic schemas for FlagForge API.
"""
import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Optional, Any, Dict

from pydantic import BaseModel, Field


# ─── Enums ────────────────────────────────────────────────────────────────────

class FlagType(str, PyEnum):
    BOOLEAN = "BOOLEAN"
    STRING = "STRING"
    NUMBER = "NUMBER"
    JSON = "JSON"


class UserRole(str, PyEnum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"


# ─── Base ─────────────────────────────────────────────────────────────────────

class BaseSchema(BaseModel):
    class Config:
        orm_mode = True
        allow_population_by_field_name = True


# ─── Organisation ─────────────────────────────────────────────────────────────

class OrganisationBase(BaseSchema):
    name: str = Field(..., description="Human-readable organisation name")
    slug: str = Field(..., description="URL-safe unique identifier")


class OrganisationCreate(OrganisationBase):
    pass


class OrganisationUpdate(BaseSchema):
    name: Optional[str] = None
    slug: Optional[str] = None


class Organisation(OrganisationBase):
    id: uuid.UUID
    created_at: datetime


# ─── Project ──────────────────────────────────────────────────────────────────

class ProjectBase(BaseSchema):
    name: str = Field(..., description="Project name")
    key: str = Field(..., description="Unique project key within organisation")


class ProjectCreate(ProjectBase):
    organisation_id: uuid.UUID


class ProjectUpdate(BaseSchema):
    name: Optional[str] = None
    key: Optional[str] = None


class Project(ProjectBase):
    id: uuid.UUID
    organisation_id: uuid.UUID
    created_at: datetime


# ─── Environment ──────────────────────────────────────────────────────────────

class EnvironmentBase(BaseSchema):
    name: str = Field(..., description="Environment name, e.g. production")


class EnvironmentCreate(EnvironmentBase):
    project_id: uuid.UUID


class EnvironmentUpdate(BaseSchema):
    name: Optional[str] = None


class Environment(EnvironmentBase):
    id: uuid.UUID
    project_id: uuid.UUID
    sdk_key: uuid.UUID
    created_at: datetime


# ─── Flag ─────────────────────────────────────────────────────────────────────

class FlagBase(BaseSchema):
    key: str = Field(..., description="Unique flag key within project, e.g. new-checkout-flow")
    name: str = Field(..., description="Display name")
    description: Optional[str] = Field(None, description="Optional description")
    flag_type: FlagType = Field(FlagType.BOOLEAN, description="Flag value type")


class FlagCreate(FlagBase):
    project_id: uuid.UUID


class FlagUpdate(BaseSchema):
    key: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    flag_type: Optional[FlagType] = None


class Flag(FlagBase):
    id: uuid.UUID
    project_id: uuid.UUID
    created_at: datetime
    archived_at: Optional[datetime] = None


# ─── Targeting Rule ───────────────────────────────────────────────────────────

class TargetingCondition(BaseModel):
    attribute: str
    operator: str
    value: Optional[Any] = None


class TargetingRuleServe(BaseModel):
    value: Any


class TargetingRule(BaseModel):
    id: str
    name: str
    conditions: List[TargetingCondition]
    serve: TargetingRuleServe
    order: int = 0


# ─── Flag Configuration ───────────────────────────────────────────────────────

class FlagConfigurationBase(BaseSchema):
    enabled: bool = False
    default_value: Any = False
    targeting_rules: List[TargetingRule] = Field(default_factory=list)
    percentage_rollout: Optional[int] = Field(None, ge=0, le=100)


class FlagConfigurationCreate(FlagConfigurationBase):
    flag_id: uuid.UUID
    environment_id: uuid.UUID


class FlagConfigurationUpdate(BaseSchema):
    enabled: Optional[bool] = None
    default_value: Optional[Any] = None
    targeting_rules: Optional[List[TargetingRule]] = None
    percentage_rollout: Optional[int] = Field(None, ge=0, le=100)


class FlagConfiguration(FlagConfigurationBase):
    id: uuid.UUID
    flag_id: uuid.UUID
    environment_id: uuid.UUID
    updated_at: Optional[datetime] = None
    updated_by: Optional[uuid.UUID] = None


# ─── User ─────────────────────────────────────────────────────────────────────
class UserBase(BaseSchema):
    email: str
    role: str = "MEMBER"


class UserCreate(UserBase):
    password: str
    organisation_id: Optional[uuid.UUID] = None
    # Optional: if registering a new org at the same time
    organisation_name: Optional[str] = None
    organisation_slug: Optional[str] = None


class UserUpdate(BaseSchema):
    email: Optional[str] = None
    role: Optional[UserRole] = None
    password: Optional[str] = None


class User(UserBase):
    id: uuid.UUID
    organisation_id: uuid.UUID
    created_at: datetime


# ─── Flag Event ───────────────────────────────────────────────────────────────

class FlagEventBase(BaseSchema):
    user_key: str
    user_attributes: Dict[str, Any] = Field(default_factory=dict)
    value_served: Any
    reason: str


class FlagEventCreate(FlagEventBase):
    flag_id: uuid.UUID
    environment_id: uuid.UUID


class FlagEvent(FlagEventBase):
    id: uuid.UUID
    flag_id: uuid.UUID
    environment_id: uuid.UUID
    evaluated_at: datetime


# ─── Auth ─────────────────────────────────────────────────────────────────────

class Token(BaseSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseSchema):
    sub: str


class Msg(BaseSchema):
    msg: str


# ─── Analytics ────────────────────────────────────────────────────────────────

class FlagAnalytics(BaseSchema):
    flag_id: uuid.UUID
    project_id: uuid.UUID
    environment_id: Optional[uuid.UUID] = None
    total_evaluations: int
    unique_users: int
    reason_distribution: Dict[str, int]
    value_distribution: Dict[str, int]
    time_series: List[Dict[str, Any]]
    granularity: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None


# ─── SDK ──────────────────────────────────────────────────────────────────────

class SDKUser(BaseModel):
    key: str
    attributes: Dict[str, Any] = Field(default_factory=dict)


class SDKEvaluationRequest(BaseModel):
    flag_key: str
    user: SDKUser


class SDKEvaluateAllRequest(BaseModel):
    user: SDKUser


class SDKEvaluationResponse(BaseModel):
    flag_key: str
    value: Any
    reason: str
    rule_name: Optional[str] = None
    variation_index: Optional[int] = None
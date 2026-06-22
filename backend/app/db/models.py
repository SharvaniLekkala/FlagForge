"""
Database models for FlagForge.
"""
import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Organisation(Base):
    """An organisation that owns projects."""
    __tablename__ = "organisations"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    projects = relationship("Project", back_populates="organisation", cascade="all, delete-orphan")
    users = relationship("User", back_populates="organisation", cascade="all, delete-orphan")


class Project(Base):
    """A project belonging to an organisation."""
    __tablename__ = "projects"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organisation_id = Column(PG_UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    key = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    organisation = relationship("Organisation", back_populates="projects")
    environments = relationship("Environment", back_populates="project", cascade="all, delete-orphan")
    flags = relationship("Flag", back_populates="project", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("organisation_id", "key", name="uq_project_org_key"),)


class Environment(Base):
    """An environment (e.g., production, staging) within a project."""
    __tablename__ = "environments"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(PG_UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    sdk_key = Column(PG_UUID(as_uuid=True), unique=True, nullable=False, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="environments")
    flag_configurations = relationship("FlagConfiguration", back_populates="environment", cascade="all, delete-orphan")
    flag_events = relationship("FlagEvent", back_populates="environment", cascade="all, delete-orphan")


class FlagType(PyEnum):
    BOOLEAN = "BOOLEAN"
    STRING = "STRING"
    NUMBER = "NUMBER"
    JSON = "JSON"


class Flag(Base):
    """A feature flag definition."""
    __tablename__ = "flags"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(PG_UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    key = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    flag_type = Column(Enum(FlagType), nullable=False, default=FlagType.BOOLEAN)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    archived_at = Column(DateTime(timezone=True), nullable=True)

    project = relationship("Project", back_populates="flags")
    flag_configurations = relationship("FlagConfiguration", back_populates="flag", cascade="all, delete-orphan")


class FlagConfiguration(Base):
    """A flag's configuration for a specific environment."""
    __tablename__ = "flag_configurations"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flag_id = Column(PG_UUID(as_uuid=True), ForeignKey("flags.id", ondelete="CASCADE"), nullable=False)
    environment_id = Column(PG_UUID(as_uuid=True), ForeignKey("environments.id", ondelete="CASCADE"), nullable=False)
    enabled = Column(Boolean, nullable=False, default=False)
    default_value = Column(JSON, nullable=False, default=False)
    targeting_rules = Column(JSON, nullable=False, default=list)
    percentage_rollout = Column(Integer, nullable=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())
    updated_by = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    flag = relationship("Flag", back_populates="flag_configurations")
    environment = relationship("Environment", back_populates="flag_configurations")

    __table_args__ = (UniqueConstraint("flag_id", "environment_id", name="uq_flag_env"),)


class UserRole(PyEnum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"


class User(Base):
    """A user account."""
    __tablename__ = "users"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.MEMBER)
    organisation_id = Column(PG_UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    organisation = relationship("Organisation", back_populates="users")


class FlagEvent(Base):
    """An evaluation event for analytics logging."""
    __tablename__ = "flag_events"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flag_id = Column(PG_UUID(as_uuid=True), ForeignKey("flags.id", ondelete="CASCADE"), nullable=False)
    environment_id = Column(PG_UUID(as_uuid=True), ForeignKey("environments.id", ondelete="CASCADE"), nullable=False)
    user_key = Column(String, nullable=False)
    user_attributes = Column(JSON, nullable=False, default=dict)
    value_served = Column(JSON, nullable=False)
    reason = Column(String, nullable=False)
    evaluated_at = Column(DateTime(timezone=True), server_default=func.now())

    flag = relationship("Flag")
    environment = relationship("Environment", back_populates="flag_events")
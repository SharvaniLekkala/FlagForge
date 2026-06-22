"""
SDK routes – authenticated by environment SDK key (Bearer token).
"""
import uuid
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from app import crud
from app.db import schemas, models
from app.deps import get_db
from app.services import flag_evaluator

router = APIRouter()


def get_environment_by_sdk_key(
    authorization: str = Header(..., alias="Authorization"),
    db: Session = Depends(get_db),
) -> models.Environment:
    """Dependency: resolves SDK key from Bearer auth header."""
    sdk_key = authorization
    if sdk_key.startswith("Bearer "):
        sdk_key = sdk_key[7:].strip()
    environment = crud.environment.get_by_sdk_key(db, sdk_key=sdk_key)
    if not environment:
        raise HTTPException(status_code=401, detail="Invalid SDK key")
    return environment


@router.post("/evaluate", response_model=schemas.SDKEvaluationResponse)
def evaluate_flag(
    *,
    db: Session = Depends(get_db),
    body: schemas.SDKEvaluationRequest,
    environment: models.Environment = Depends(get_environment_by_sdk_key),
) -> Any:
    """
    Evaluate a single feature flag for a user.

    Authenticated via SDK key (Bearer token in Authorization header).
    """
    result = flag_evaluator.evaluate(
        db=db,
        environment=environment,
        flag_key=body.flag_key,
        user_key=body.user.key,
        user_attributes=body.user.attributes,
    )
    return result


@router.post("/evaluate-all")
def evaluate_all_flags(
    *,
    db: Session = Depends(get_db),
    body: schemas.SDKEvaluateAllRequest,
    environment: models.Environment = Depends(get_environment_by_sdk_key),
) -> Dict[str, Any]:
    """
    Evaluate all flags for an environment in one request.
    Used for SDK initialisation / local cache warm-up.
    Returns a dict of flag_key → full evaluation result.
    """
    results = flag_evaluator.evaluate_all(
        db=db,
        environment=environment,
        user_key=body.user.key,
        user_attributes=body.user.attributes,
    )
    return results
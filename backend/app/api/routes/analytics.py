"""
Analytics routes.
"""
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, text

from app import crud
from app.db import schemas, models
from app.deps import get_db, get_current_active_user

router = APIRouter()


@router.get("/projects/{project_id}/flags/{flag_id}/analytics", response_model=schemas.FlagAnalytics)
def read_flag_analytics(
    project_id: uuid.UUID,
    flag_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user),
    environment_id: Optional[uuid.UUID] = Query(None),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    granularity: str = Query("day", regex="^(hour|day|week)$"),
) -> Any:
    """
    Return flag evaluation analytics.

    Query params:
    - environment_id: filter to a specific environment
    - from/to: ISO 8601 date strings
    - granularity: hour|day|week
    """
    project = crud.project.get(db, id=project_id)
    if not project or project.organisation_id != current_user.organisation_id:
        raise HTTPException(status_code=404, detail="Project not found")

    flag = crud.flag.get(db, id=flag_id)
    if not flag or flag.project_id != project_id:
        raise HTTPException(status_code=404, detail="Flag not found")

    query = db.query(models.FlagEvent).filter(models.FlagEvent.flag_id == flag_id)
    if environment_id:
        query = query.filter(models.FlagEvent.environment_id == environment_id)
    if from_date:
        query = query.filter(models.FlagEvent.evaluated_at >= from_date)
    if to_date:
        query = query.filter(models.FlagEvent.evaluated_at <= to_date)

    total_evaluations = query.count()
    unique_users = query.with_entities(models.FlagEvent.user_key).distinct().count()

    reason_counts = (
        query.with_entities(models.FlagEvent.reason, func.count(models.FlagEvent.id))
        .group_by(models.FlagEvent.reason)
        .all()
    )
    reason_distribution: Dict[str, int] = {r: c for r, c in reason_counts}

    # Simplified value distribution (cast JSON to text for grouping)
    value_distribution: Dict[str, int] = {}
    try:
        val_counts = (
            query.with_entities(
                func.cast(models.FlagEvent.value_served, models.Base.metadata.bind.dialect.type_descriptor(models.JSON())).label("v"),
                func.count(models.FlagEvent.id),
            )
            .group_by("v")
            .all()
        )
        value_distribution = {str(v): c for v, c in val_counts}
    except Exception:
        pass

    # Time series
    if granularity == "hour":
        trunc = "hour"
    elif granularity == "week":
        trunc = "week"
    else:
        trunc = "day"

    time_series: List[Dict] = []
    try:
        ts_rows = (
            query.with_entities(
                func.date_trunc(trunc, models.FlagEvent.evaluated_at).label("period"),
                func.count(models.FlagEvent.id).label("count"),
            )
            .group_by("period")
            .order_by("period")
            .all()
        )
        time_series = [{"period": str(row.period), "count": row.count} for row in ts_rows]
    except Exception:
        pass

    return {
        "flag_id": flag_id,
        "project_id": project_id,
        "environment_id": environment_id,
        "total_evaluations": total_evaluations,
        "unique_users": unique_users,
        "reason_distribution": reason_distribution,
        "value_distribution": value_distribution,
        "time_series": time_series,
        "granularity": granularity,
        "from_date": from_date,
        "to_date": to_date,
    }
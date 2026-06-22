"""
Celery tasks for FlagForge.
"""
import json
import logging
import uuid
from typing import Any, Dict

import redis
from celery import Celery
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal

logger = logging.getLogger(__name__)

# Celery app
celery_app = Celery(
    "flagforge",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]


def _get_redis():
    return redis.from_url(settings.REDIS_URL, decode_responses=True)


@celery_app.task(name="log_evaluation", ignore_result=True)
def log_evaluation(
    flag_id: str,
    environment_id: str,
    user_key: str,
    user_attributes: Dict[str, Any],
    value_served: Any,
    reason: str,
) -> None:
    """
    Log a flag evaluation event to the database asynchronously.
    Called fire-and-forget after every SDK evaluation.
    """
    from app.db import models  # local import to avoid circular
    db: Session = SessionLocal()
    try:
        event = models.FlagEvent(
            flag_id=uuid.UUID(flag_id),
            environment_id=uuid.UUID(environment_id),
            user_key=user_key,
            user_attributes=user_attributes,
            value_served=value_served,
            reason=reason,
        )
        db.add(event)
        db.commit()
        logger.info(f"Logged evaluation: flag={flag_id}, user={user_key}, reason={reason}")
    except Exception as e:
        logger.error(f"Error logging evaluation: {e}")
        db.rollback()
    finally:
        db.close()


@celery_app.task(name="invalidate_cache", ignore_result=True)
def invalidate_cache(sdk_key: str, flag_key: str, environment_id: str) -> None:
    """
    Invalidate all cached evaluations for a specific flag in an environment,
    then publish a pub-sub message so WebSocket connections push the update to SDKs.
    """
    r = _get_redis()
    try:
        # Delete matching cache keys: eval:{sdk_key}:{flag_key}:*
        pattern = f"eval:{sdk_key}:{flag_key}:*"
        cursor = 0
        deleted = 0
        while True:
            cursor, keys = r.scan(cursor, match=pattern, count=100)
            if keys:
                r.delete(*keys)
                deleted += len(keys)
            if cursor == 0:
                break
        logger.info(f"Invalidated {deleted} cache keys for pattern {pattern}")

        # Publish pub-sub message so WebSocket listeners push the update
        channel = f"flags:{environment_id}"
        message = json.dumps({"event": "flag_updated", "flag_key": flag_key, "sdk_key": sdk_key})
        r.publish(channel, message)
        logger.info(f"Published flag_updated to channel {channel}")
    except Exception as e:
        logger.error(f"Error in invalidate_cache: {e}")
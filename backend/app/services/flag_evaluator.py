"""
Flag evaluation engine – the heart of FlagForge.

Evaluation order:
  1. Flag disabled  → default_value, reason=FLAG_DISABLED
  2. Targeting rules (in order) → first match wins
  3. Percentage rollout (MurmurHash3)
  4. Default value
"""
import hashlib
import json
import logging
from typing import Any, Dict, List, Optional

import mmh3
import redis as redis_lib
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import models

logger = logging.getLogger(__name__)

# Redis client – separate from Celery backend
_redis_client: Optional[redis_lib.Redis] = None

CACHE_TTL = 5  # seconds


def get_redis() -> redis_lib.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis_lib.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


# ─── Cache helpers ────────────────────────────────────────────────────────────

def _cache_key(sdk_key: str, flag_key: str, user_key: str) -> str:
    return f"eval:{sdk_key}:{flag_key}:{user_key}"


def _get_cached(key: str) -> Optional[Dict]:
    try:
        raw = get_redis().get(key)
        if raw:
            return json.loads(raw)
    except Exception as e:
        logger.warning(f"Redis get error: {e}")
    return None


def _set_cached(key: str, value: Dict) -> None:
    try:
        get_redis().setex(key, CACHE_TTL, json.dumps(value))
    except Exception as e:
        logger.warning(f"Redis set error: {e}")


# ─── Hashing ──────────────────────────────────────────────────────────────────

def _percentage_bucket(user_key: str, flag_key: str) -> int:
    """
    Returns a deterministic integer 0–99 using MurmurHash3.
    Same user + same flag → always the same bucket.
    """
    seed_str = f"{user_key}:{flag_key}"
    return mmh3.hash(seed_str, signed=False) % 100


# ─── Condition evaluation ─────────────────────────────────────────────────────

def _eval_condition(condition: Dict, user_attributes: Dict) -> bool:
    attr = condition.get("attribute", "")
    op = condition.get("operator", "")
    cond_val = condition.get("value")
    user_val = user_attributes.get(attr)

    if op == "is_null":
        return user_val is None
    if op == "is_not_null":
        return user_val is not None
    if user_val is None:
        return False

    try:
        if op == "equals":
            return user_val == cond_val
        if op == "not_equals":
            return user_val != cond_val
        if op == "contains":
            return str(cond_val) in str(user_val)
        if op == "not_contains":
            return str(cond_val) not in str(user_val)
        if op == "starts_with":
            return str(user_val).startswith(str(cond_val))
        if op == "ends_with":
            return str(user_val).endswith(str(cond_val))
        if op == "greater_than":
            return float(user_val) > float(cond_val)
        if op == "less_than":
            return float(user_val) < float(cond_val)
        if op == "in":
            return user_val in cond_val
        if op == "not_in":
            return user_val not in cond_val
    except Exception:
        pass
    return False


def _eval_targeting_rules(rules: List[Dict], user_attributes: Dict) -> Optional[Dict]:
    """Return first matching rule dict, or None."""
    sorted_rules = sorted(rules, key=lambda r: r.get("order", 0))
    for rule in sorted_rules:
        conditions = rule.get("conditions", [])
        if all(_eval_condition(c, user_attributes) for c in conditions):
            return rule
    return None


# ─── Main evaluation ──────────────────────────────────────────────────────────

def evaluate(
    db: Session,
    environment: models.Environment,
    flag_key: str,
    user_key: str,
    user_attributes: Dict[str, Any],
) -> Dict:
    """
    Evaluate a single flag for a given user in the given environment.
    Returns a result dict with keys: flag_key, value, reason, rule_name?, variation_index?.
    """
    sdk_key = str(environment.sdk_key)

    # 1. Look up flag
    flag = (
        db.query(models.Flag)
        .filter(
            models.Flag.key == flag_key,
            models.Flag.project_id == environment.project_id,
            models.Flag.archived_at.is_(None),
        )
        .first()
    )
    if not flag:
        return {"flag_key": flag_key, "value": None, "reason": "FLAG_NOT_FOUND"}

    # 2. Look up configuration
    config = (
        db.query(models.FlagConfiguration)
        .filter(
            models.FlagConfiguration.flag_id == flag.id,
            models.FlagConfiguration.environment_id == environment.id,
        )
        .first()
    )
    if not config:
        return {"flag_key": flag_key, "value": None, "reason": "NO_CONFIG"}

    # 3. Flag disabled fast-path
    if not config.enabled:
        result = {
            "flag_key": flag_key,
            "value": config.default_value,
            "reason": "FLAG_DISABLED",
        }
        _log_async(flag.id, environment.id, user_key, user_attributes, config.default_value, "FLAG_DISABLED")
        return result

    # 4. Check cache (only for enabled flags – disabled result skips cache)
    ck = _cache_key(sdk_key, flag_key, user_key)
    cached = _get_cached(ck)
    if cached:
        return cached

    # 5. Targeting rules
    rules = config.targeting_rules or []
    matched_rule = _eval_targeting_rules(rules, user_attributes)
    if matched_rule:
        value = matched_rule.get("serve", {}).get("value")
        result = {
            "flag_key": flag_key,
            "value": value,
            "reason": "TARGETING_RULE",
            "rule_name": matched_rule.get("name"),
            "variation_index": 0,
        }
        _set_cached(ck, result)
        _log_async(flag.id, environment.id, user_key, user_attributes, value, "TARGETING_RULE")
        return result

    # 6. Percentage rollout
    if config.percentage_rollout is not None:
        bucket = _percentage_bucket(user_key, flag_key)
        if bucket < config.percentage_rollout:
            reason = "PERCENTAGE_ROLLOUT"
            value = True
        else:
            reason = "NOT_IN_ROLLOUT"
            value = False
        result = {"flag_key": flag_key, "value": value, "reason": reason}
        _set_cached(ck, result)
        _log_async(flag.id, environment.id, user_key, user_attributes, value, reason)
        return result

    # 7. Default
    value = config.default_value
    result = {"flag_key": flag_key, "value": value, "reason": "DEFAULT"}
    _set_cached(ck, result)
    _log_async(flag.id, environment.id, user_key, user_attributes, value, "DEFAULT")
    return result


def evaluate_all(
    db: Session,
    environment: models.Environment,
    user_key: str,
    user_attributes: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate all non-archived flags for an environment in one shot."""
    flags = (
        db.query(models.Flag)
        .filter(
            models.Flag.project_id == environment.project_id,
            models.Flag.archived_at.is_(None),
        )
        .all()
    )
    results: Dict[str, Any] = {}
    for flag in flags:
        try:
            res = evaluate(db, environment, flag.key, user_key, user_attributes)
            results[flag.key] = res
        except Exception as e:
            logger.error(f"Error evaluating flag {flag.key}: {e}")
    return results


# ─── Async logging helper ─────────────────────────────────────────────────────

def _log_async(flag_id, environment_id, user_key, user_attributes, value_served, reason):
    """Fire-and-forget Celery task to log evaluation."""
    try:
        from app.workers.tasks import log_evaluation  # avoid circular import
        log_evaluation.delay(
            flag_id=str(flag_id),
            environment_id=str(environment_id),
            user_key=user_key,
            user_attributes=user_attributes,
            value_served=value_served,
            reason=reason,
        )
    except Exception as e:
        logger.warning(f"Could not enqueue log_evaluation: {e}")
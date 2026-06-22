"""
Flag evaluation logic.
This mirrors the backend's flag_evaluator.py but is kept lightweight for the SDK.
In practice, the SDK relies on the backend for evaluation and caches the results.
"""

import json
import mmh3
from typing import Any, Dict, List, Optional


def _hash_percentage(user_key: str, flag_key: str) -> int:
    """
    Returns a deterministic integer between 0 and 99 based on the user_key and flag_key.
    Uses MurmurHash3.
    """
    hash_value = mmh3.hash(f"{user_key}:{flag_key}", signed=False)
    return hash_value % 100


def _evaluate_flag_condition(condition: dict, user_attributes: dict) -> bool:
    """
    Evaluate a single condition.
    condition: { "attribute": str, "operator": str, "value": Any }
    """
    attribute = condition["attribute"]
    operator = condition["operator"]
    condition_value = condition["value"]

    # Get the user attribute value
    user_value = user_attributes.get(attribute)

    # Handle null checks
    if operator == "is_null":
        return user_value is None
    if operator == "is_not_null":
        return user_value is not None

    # If the attribute is missing, the condition fails (unless it's a null check, already handled)
    if user_value is None:
        return False

    # Compare based on operator
    if operator == "equals":
        return user_value == condition_value
    if operator == "not_equals":
        return user_value != condition_value
    if operator == "contains":
        return condition_value in user_value
    if operator == "not_contains":
        return condition_value not in user_value
    if operator == "starts_with":
        return user_value.startswith(condition_value)
    if operator == "ends_with":
        return user_value.endswith(condition_value)
    if operator == "greater_than":
        return user_value > condition_value
    if operator == "less_than":
        return user_value < condition_value
    if operator == "in":
        return user_value in condition_value
    if operator == "not_in":
        return user_value not in condition_value

    # If unknown operator, return False
    return False


def _evaluate_targeting_rules(
    targeting_rules: List[dict], user_attributes: dict
) -> Optional[dict]:
    """
    Evaluate targeting rules in order.
    Returns the first matching rule, or None if no rule matches.
    """
    for rule in targeting_rules:
        # Check all conditions for the rule
        all_match = True
        for condition in rule["conditions"]:
            if not _evaluate_flag_condition(condition, user_attributes):
                all_match = False
                break
        if all_match:
            return rule
    return None


def evaluate_flag(
    flag_config: Dict[str, Any],
    user_key: str,
    user_attributes: Dict[str, Any],
) -> Any:
    """
    Evaluate a flag given its configuration and user context.
    Returns the evaluated value.
    This function is not used in the current SDK implementation but is kept for completeness.
    """
    enabled = flag_config.get("enabled", False)
    if not enabled:
        return flag_config.get("default_value")

    targeting_rules = flag_config.get("targeting_rules", [])
    match = _evaluate_targeting_rules(targeting_rules, user_attributes)
    if match:
        return match["serve"]["value"]

    percentage_rollout = flag_config.get("percentage_rollout")
    if percentage_rollout is not None:
        bucket = _hash_percentage(user_key, flag_config["key"])
        if bucket < percentage_rollout:
            return True
        else:
            return False

    return flag_config.get("default_value")
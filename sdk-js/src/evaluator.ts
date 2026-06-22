/**
 * Flag evaluation logic.
 * This mirrors the backend's flag_evaluator.ts but is kept lightweight for the SDK.
 * In practice, the SDK relies on the backend for evaluation and caches the results.
 */

export function hashPercentage(userKey: string, flagKey: string): number {
  // Simple hash function for demonstration; in production use a proper library like murmurhash3js
  let hash = 0;
  for (let i = 0; i < userKey.length + flagKey.length; i++) {
    const charCode =
      i < userKey.length
        ? userKey.charCodeAt(i)
        : flagKey.charCodeAt(i - userKey.length);
    hash = (hash << 5) - hash + charCode;
    hash = hash & hash; // Convert to 32bit integer
  }
  return Math.abs(hash) % 100;
}

export function evaluateFlagCondition(
  condition: { attribute: string; operator: string; value: any },
  userAttributes: Record<string, any>
): boolean {
  const { attribute, operator, value } = condition;
  const userValue = userAttributes[attribute];

  // Handle null checks
  if (operator === "is_null") return userValue === null;
  if (operator === "is_not_null") return userValue !== null;

  // If the attribute is missing, the condition fails (unless it's a null check, already handled)
  if (userValue === null && userValue !== undefined) {
    // Actually, if the attribute is not present, userValue will be undefined
    return false;
  }

  // Compare based on operator
  switch (operator) {
    case "equals":
      return userValue === value;
    case "not_equals":
      return userValue !== value;
    case "contains":
      return String(userValue).includes(String(value));
    case "not_contains":
      return !String(userValue).includes(String(value));
    case "starts_with":
      return String(userValue).startsWith(String(value));
    case "ends_with":
      return String(userValue).endsWith(String(value));
    case "greater_than":
      return parseFloat(userValue) > parseFloat(value);
    case "less_than":
      return parseFloat(userValue) < parseFloat(value);
    case "in":
      if (Array.isArray(value)) {
        return value.includes(userValue);
      }
      return false;
    case "not_in":
      if (Array.isArray(value)) {
        return !value.includes(userValue);
      }
      return true;
    default:
      return false;
  }
}

export function evaluateTargetingRules(
  targetingRules: Array<{
    id: string;
    name: string;
    conditions: Array<{
      attribute: string;
      operator: string;
      value: any;
    }>;
    serve: { value: any };
    order: number;
  }>,
  userAttributes: Record<string, any>
): { id: string; name: string; serve: { value: any } } | null {
  for (const rule of targetingRules) {
    let allMatch = true;
    for (const condition of rule.conditions) {
      if (!evaluateFlagCondition(condition, userAttributes)) {
        allMatch = false;
        break;
      }
    }
    if (allMatch) {
      return {
        id: rule.id,
        name: rule.name,
        serve: rule.serve,
      };
    }
  }
  return null;
}

export function evaluateFlag(
  flagConfig: {
    key: string;
    enabled: boolean;
    defaultValue: any;
    targetingRules: Array<{
      id: string;
      name: string;
      conditions: Array<{
        attribute: string;
        operator: string;
        value: any;
      }>;
      serve: { value: any };
      order: number;
    }>;
    percentageRollout?: number;
  },
  userKey: string,
  userAttributes: Record<string, any>
): any {
  if (!flagConfig.enabled) {
    return flagConfig.defaultValue;
  }

  const targetingMatch = evaluateTargetingRules(
    flagConfig.targetingRules,
    userAttributes
  );
  if (targetingMatch) {
    return targetingMatch.serve.value;
  }

  if (flagConfig.percentageRollout !== undefined) {
    const bucket = hashPercentage(userKey, flagConfig.key);
    if (bucket < flagConfig.percentageRollout) {
      return true;
    }
    return false;
  }

  return flagConfig.defaultValue;
}
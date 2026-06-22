# FlagForge Python SDK

A Python client for the FlagForge feature flag platform.

## Installation

```bash
pip install flagforge-python
```

## Quickstart

```python
from flagforge import FlagForge

# Initialize the client with your environment's SDK key
ff = FlagForge(sdk_key="your-environment-sdk-key")

# Identify a user (optional, but recommended for targeting)
user = {
    "key": "user-123",
    "attributes": {
        "plan": "beta",
        "country": "NL"
    }
}
ff.identify(user)

# Check if a flag is enabled
if ff.is_enabled("new-checkout-flow"):
    show_new_checkout()

# Get a flag's value (with fallback)
button_text = ff.get_value("checkout-button-text", default="Buy now")
```

## API Reference

### `FlagForge(sdk_key: str, *, poll_interval: int = 5)`

Initialize the SDK.

- `sdk_key`: The SDK key for your environment (found in the dashboard).
- `poll_interval`: How often (in seconds) to poll for flag updates if WebSocket is not available (default: 5).

### `identify(user: dict) -> None`

Register a user for targeting. The user dictionary must contain:
- `key`: A unique identifier for the user (string).
- `attributes`: A dictionary of attributes for targeting (e.g., `{"plan": "beta"}`).

Calling `identify` triggers an initial fetch of all flag configurations and establishes a WebSocket connection for real-time updates.

### `is_enabled(flag_key: str, user_key: str = None) -> bool`

Check if a flag is enabled for a given user.

- If `user_key` is provided, it overrides the currently identified user.
- Returns `True` if the flag is enabled, `False` otherwise.

### `get_value(flag_key: str, user_key: str = None, default: Any = None) -> Any`

Get the evaluated value of a flag.

- If `user_key` is provided, it overrides the currently identified user.
- If `default` is provided, it is returned if an error occurs during evaluation.
- Returns the evaluated value (could be any JSON type).

### `reload() -> None`

Force a reload of all flag configurations from the server (bypassing cache).

## How it works

The FlagForge Python SDK operates in two modes:

1. **WebSocket mode (preferred)**: Upon initialization, the SDK connects to the FlagForge backend via WebSocket to receive real-time updates to flag configurations. All flag evaluations are performed locally in memory, ensuring zero-latency responses.

2. **Polling fallback**: If the WebSocket connection fails, the SDK falls back to polling the `/sdk/evaluate-all` endpoint at the specified interval.

The SDK uses a thread-safe local cache (protected by an RLock) to store flag configurations. When a flag configuration update is received via WebSocket (or polling), the cache is updated.

Evaluation logic mirrors the backend's `flag_evaluator.py`:
1. If the flag is disabled, return the default value.
2. Evaluate targeting rules in order.
3. If a percentage rollout is defined, use deterministic hashing (MurmurHash3) to decide.
4. Otherwise, return the default value.

All evaluations are logged asynchronously to the backend via the `/sdk/evaluate` endpoint (fire-and-forget) for analytics.

## Development

To develop the SDK locally:

```bash
# Clone the repository
git clone https://github.com/SharvaniLekkala/FlagForge.git
cd flagforge/sdk-python

# Install in development mode
pip install -e .
```

Run tests:

```bash
pytest
```

## Publishing

To publish a new version to PyPI:

```bash
# Bump version in pyproject.toml
# Build the distribution
python -m build

# Upload to PyPI
twine upload dist/*
```
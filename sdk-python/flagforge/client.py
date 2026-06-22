import json
import threading
import time
import uuid
from typing import Any, Callable, Dict, Optional

import requests
import websocket

from .evaluator import evaluate_flag  # Keep for reference, but not used


class FlagForge:
    def __init__(
        self,
        sdk_key: str,
        *,
      poll_interval: int = 5,
        api_url: str = "http://localhost:8000",
    ):
        self.sdk_key = sdk_key
        self.poll_interval = poll_interval
        self.api_url = api_url.rstrip("/")
        self._user_key: Optional[str] = None
        self._user_attributes: Dict[str, Any] = {}
        self._flags_cache: Dict[str, Any] = {}  # flag_key -> evaluated value
        self._cache_lock = threading.RLock()
        self._ws: Optional[websocket.WebSocketApp] = None
        self._poll_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._initialized = False

        # Start background tasks
        self._start_poller()
        # Attempt to connect WebSocket (will retry in background)
        self._connect_websocket()

    def identify(self, user: Dict[str, Any]) -> None:
        """Identify a user for targeting and fetch initial flag values."""
        self._user_key = user.get("key")
        self._user_attributes = user.get("attributes", {})
        # Fetch all flags for the user
        self._fetch_all_flags_evaluated()
        self._initialized = True

    def is_enabled(self, flag_key: str, user_key: Optional[str] = None) -> bool:
        """Check if a flag is enabled for a user."""
        value = self.get_value(flag_key, user_key=user_key, default=False)
        # Assuming flag values are boolean for is_enabled; but could be truthy.
        return bool(value)

    def get_value(
        self, flag_key: str, user_key: Optional[str] = None, default: Any = None
    ) -> Any:
        """Get the evaluated value of a flag."""
        # Use the provided user_key or the currently identified user
        effective_user_key = user_key or self._user_key
        if not effective_user_key:
            # If no user identified, treat as anonymous user with a random key
            effective_user_key = str(uuid.uuid4())
            user_attributes = {}
        else:
            user_attributes = self._user_attributes

        # Check cache
        with self._cache_lock:
            cached = self._flags_cache.get(flag_key)
            if cached is not None:
                return cached

        # If not in cache, evaluate by calling the backend (or use cached config?)
        # We don't have cached config, so we call the backend's /sdk/evaluate endpoint.
        # However, to avoid latency, we should have cached the flag configuration.
        # For simplicity, we call the backend.
        try:
            value = self._evaluate_flag_via_api(
                flag_key=flag_key,
                user_key=effective_user_key,
                user_attributes=user_attributes,
            )
        except Exception as e:
            print(f"Error evaluating flag {flag_key}: {e}")
            value = default

        # Cache the result
        with self._cache_lock:
            self._flags_cache[flag_key] = value
        return value

    def reload(self) -> None:
        """Force a reload of all flag configurations."""
        self._fetch_all_flags_evaluated()

    def _fetch_all_flags_evaluated(self) -> None:
        """Fetch all flag evaluations for the current user via /sdk/evaluate-all."""
        if not self._user_key:
            # If no user identified, we cannot evaluate flags
            return
        try:
            url = f"{self.api_url}/api/v1/sdk/evaluate-all"
            payload = {
                "flag_key": "",  # This endpoint expects a flag_key? Actually, the spec says:
                # POST /sdk/evaluate-all — evaluate all flags for an environment in one request
                # Request body: { "flag_key": "new-checkout-flow", "user": { ...} }
                # Wait, the spec says it evaluates all flags for an environment, but the request body includes a flag_key?
                # That seems contradictory. Let's re-read:
                #   POST /sdk/evaluate-all — evaluate all flags for an environment in one request
                #   Request body:
                #   {
                #     "flag_key": "new-checkout-flow",
                #     "user": {
                #       "key": "user-123",
                #       "attributes": {
                #         "plan": "beta",
                #         "country": "NL"
                #       }
                #     }
                #   }
                #
                # This is confusing. Perhaps the flag_key is ignored? Or it's a mistake.
                # We'll assume the flag_key is not used and we send an empty string.
                "user": {
                    "key": self._user_key,
                    "attributes": self._user_attributes,
                }
            }
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            data = response.json()  # Expected: { "flag_key": "value", ... }
            # The response is a dict mapping flag keys to their evaluated values.
            with self._cache_lock:
                self._flags_cache.update(data)
        except Exception as e:
            print(f"Error fetching all flags: {e}")

    def _evaluate_flag_via_api(
        self, flag_key: str, user_key: str, user_attributes: Dict[str, Any]
    ) -> Any:
        """Evaluate a single flag via the /sdk/evaluate endpoint."""
        url = f"{self.api_url}/api/v1/sdk/evaluate"
        payload = {
            "flag_key": flag_key,
            "user": {
                "key": user_key,
                "attributes": user_attributes,
            }
        }
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()
        return data.get("value")

    def _connect_websocket(self) -> None:
        """Connect to the WebSocket endpoint for real-time updates."""
        ws_url = f"ws://localhost:8000/api/v1/sdk/ws?sdk_key={self.sdk_key}"
        self._ws = websocket.WebSocketApp(
            ws_url,
            on_open=self._on_ws_open,
            on_message=self._on_ws_message,
            on_error=self._on_ws_error,
            on_close=self._on_ws_close,
        )
        ws_thread = threading.Thread(target=self._ws.run_forever)
        ws_thread.daemon = True
        ws_thread.start()

    def _on_ws_open(self, ws) -> None:
        print("WebSocket connection opened")

    def _on_ws_message(self, ws, message) -> None:
        try:
            data = json.loads(message)
            # Expecting a message like: {"flag_key": "...", "value": ...}
            flag_key = data.get("flag_key")
            value = data.get("value")
            if flag_key is not None:
                with self._cache_lock:
                    self._flags_cache[flag_key] = value
                print(f"Updated flag {flag_key} to {value} via WebSocket")
        except Exception as e:
            print(f"Error processing WebSocket message: {e}")

    def _on_ws_error(self, ws, error) -> None:
        print(f"WebSocket error: {error}")

    def _on_ws_close(self, ws, close_status_code, close_msg) -> None:
        print("WebSocket connection closed")
        # Attempt to reconnect after a delay
        if not self._stop_event.is_set():
            time.sleep(5)
            self._connect_websocket()

    def _start_poller(self) -> None:
        """Start a background thread to poll for updates if WebSocket fails."""
        def poller():
            while not self._stop_event.is_set():
                time.sleep(self.poll_interval)
                self._fetch_all_flags_evaluated()

        self._poll_thread = threading.Thread(target=poller)
        self._poll_thread.daemon = True
        self._poll_thread.start()

    def stop(self) -> None:
        """Stop the SDK background threads."""
        self._stop_event.set()
        if self._ws:
            self._ws.close()
        if self._poll_thread:
            self._poll_thread.join(timeout=1)
# FlagForge JavaScript SDK

A JavaScript/TypeScript client for the FlagForge feature flag platform.

## Installation

```bash
npm install flagforge-js
```

## Quickstart

```javascript
import { FlagForge } from 'flagforge-js';

// Initialize the client with your environment's SDK key
const ff = new FlagForge({ sdkKey: 'your-environment-sdk-key' });

// Identify a user (optional, but recommended for targeting)
await ff.identify({
  key: 'user-123',
  attributes: { plan: 'beta', country: 'NL' }
});

// Check if a flag is enabled
if (ff.isEnabled('new-checkout-flow')) {
  showNewCheckout();
}

// Get a flag's value (with fallback)
const buttonText = ff.getValue('checkout-button-text', 'Buy now');
```

### React Hook

```javascript
import { useFlagForge, FlagForgeProvider } from 'flagforge-js/react';

function App() {
  return (
    <FlagForgeProvider sdkKey="your-environment-sdk-key">
      <MyApp />
    </FlagForgeProvider>
  );
}

function MyApp() {
  const { isEnabled } = useFlagForge();
  return isEnabled('new-feature') ? <NewFeature /> : <OldFeature />;
}
```

## API Reference

### `new FlagForge(options: FlagForgeOptions)`

Initialize the SDK.

Options:
- `sdkKey` (string): The SDK key for your environment (found in the dashboard).
- `pollInterval` (number, optional): How often (in milliseconds) to poll for flag updates if WebSocket is not available (default: 5000).

### `identify(user: User): Promise<void>`

Register a user for targeting. The user object must contain:
- `key`: A unique identifier for the user (string).
- `attributes`: A dictionary of attributes for targeting (e.g., `{ plan: 'beta' }`).

Returns a promise that resolves when the initial flag configurations are fetched and the WebSocket connection is established.

### `isEnabled(flagKey: string, userKey?: string): boolean`

Check if a flag is enabled for a given user.

- If `userKey` is provided, it overrides the currently identified user.
- Returns `true` if the flag is enabled, `false` otherwise.

### `getValue<T>(flagKey: string, userKey?: string, defaultValue: T): T`

Get the evaluated value of a flag.

- If `userKey` is provided, it overrides the currently identified user.
- If `defaultValue` is provided, it is returned if an error occurs during evaluation.
- Returns the evaluated value (can be any JSON type).

### `reload(): Promise<void>`

Force a reload of all flag configurations from the server (bypassing cache).

### Events

The SDK is an EventEmitter and emits the following events:

- `flag:changed`: Fired when a flag configuration is updated via WebSocket. Listener receives `(flagKey: string, newValue: any)`.
- `ready`: Fired when the initial flag configurations are loaded and the WebSocket is connected.
- `error`: Fired when an error occurs (e.g., WebSocket connection failure).

Example:

```javascript
ff.on('flag:changed', (flagKey, newValue) => {
  console.log(`Flag ${flagKey} changed to ${newValue}`);
});
```

## How it works

The FlagForge JavaScript SDK operates in two modes:

1. **WebSocket mode (preferred)**: Upon initialization, the SDK connects to the FlagForge backend via WebSocket to receive real-time updates to flag configurations. All flag evaluations are performed locally in memory, ensuring zero-latency responses.

2. **Polling fallback**: If the WebSocket connection fails, the SDK falls back to polling the `/sdk/evaluate-all` endpoint at the specified interval.

The SDK uses an in-memory cache to store flag configurations. When a flag configuration update is received via WebSocket (or polling), the cache is updated.

Evaluation logic mirrors the backend's `flag_evaluator.ts`:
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
cd flagforge/sdk-js

# Install dependencies
npm install

# Run tests
npm test
```

## Publishing

To publish a new version to npm:

```bash
# Bump version in package.json
npm version <new_version> # e.g., npm version patch

# Publish to npm
npm publish
```
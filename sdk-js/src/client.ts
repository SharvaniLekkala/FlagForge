import { evaluateFlag } from "./evaluator";

export class FlagForge {
  private sdkKey: string;
  private pollInterval: number;
  private apiUrl: string;
  private userKey: string | null = null;
  private userAttributes: Record<string, any> = {};
  private flagsCache: Map<string, any> = new Map();
  private ws: WebSocket | null = null;
  private pollTimer: number | null = null;
  private stopEvent: boolean = false;
  private initialized: boolean = false;
  private listeners: Map<string, Set<(value: any) => void>> = new Map();

  constructor(
    sdkKey: string,
    options: {
      pollInterval?: number;
      apiUrl?: string;
    } = {}
  ) {
    this.sdkKey = sdkKey;
    this.pollInterval = options.pollInterval ?? 5000; // milliseconds
    this.apiUrl = (options.apiUrl ?? "http://localhost:8000").replace(
      /\/$/,
      ""
    );

    this.startPoller();
    this.connectWebSocket();
  }

  /**
   * Identify a user for targeting and fetch initial flag values.
   */
  async identify(user: { key: string; attributes?: Record<string, any> }) {
    this.userKey = user.key;
    this.userAttributes = user.attributes ?? {};
    await this.fetchAllFlagsEvaluated();
    this.initialized = true;
    this.emit("ready");
  }

  /**
   * Check if a flag is enabled for a user.
   */
  isEnabled(flagKey: string, userKey?: string): boolean {
    const value = this.getValue(flagKey, userKey, false);
    return !!value;
  }

  /**
   * Get the evaluated value of a flag.
   */
  async getValue(
    flagKey: string,
    userKey?: string,
    defaultValue: any = undefined
  ): Promise<any> {
    const effectiveUserKey = userKey ?? this.userKey;
    const attributes =
      userKey !== undefined
        ? {} // If userKey is provided, we don't have attributes? We'll assume empty for simplicity.
        : this.userAttributes;

    // Check cache
    if (this.flagsCache.has(flagKey)) {
      return this.flagsCache.get(flagKey)!;
    }

    // If not in cache, evaluate by calling the backend
    try {
      const value = await this.evaluateFlagViaApi(
        flagKey,
        effectiveUserKey ?? "",
        attributes
      );
      this.flagsCache.set(flagKey, value);
      return value;
    } catch (e) {
      console.error(`Error evaluating flag ${flagKey}:`, e);
      return defaultValue;
    }
  }

  /**
   * Force a reload of all flag configurations.
   */
  async reload() {
    await this.fetchAllFlagsEvaluated();
  }

  /**
   * Add an event listener for flag changes.
   * @param flagKey The flag key to listen for, or "*" for all flags.
   * @param callback Function to call when the flag changes.
   */
  on(flagKey: string, callback: (value: any) => void) {
    if (!this.listeners.has(flagKey)) {
      this.listeners.set(flagKey, new Set());
    }
    this.listeners.get(flagKey)!.add(callback);
  }

  /**
   * Remove an event listener.
   */
  off(flagKey: string, callback: (value: any) => void) {
    const listeners = this.listeners.get(flagKey);
    if (listeners) {
      listeners.delete(callback);
      if (listeners.size === 0) {
        this.listeners.delete(flagKey);
      }
    }
  }

  private emit(flagKey: string, value: any) {
    // Emit to specific flag listeners
    const specificListeners = this.listeners.get(flagKey);
    if (specificListeners) {
      for (const cb of specificListeners) {
        cb(value);
      }
    }
    // Emit to wildcard listeners
    const wildcardListeners = this.listeners.get("*");
    if (wildcardListeners) {
      for (const cb of wildcardListeners) {
        cb(value);
      }
    }
  }

  // --- Private methods ---

  private async fetchAllFlagsEvaluated() {
    if (!this.userKey) return;
    try {
      const response = await fetch(
        `${this.apiUrl}/api/v1/sdk/evaluate-all`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            flag_key: "", // As per spec, we send an empty flag_key? We'll keep it.
            user: {
              key: this.userKey,
              attributes: this.userAttributes,
            },
          }),
        }
      );
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json(); // Expect { flag_key: value, ... }
      for (const [key, value] of Object.entries(data)) {
        this.flagsCache.set(key, value);
        this.emit(key, value);
      }
    } catch (e) {
      console.error("Error fetching all flags:", e);
    }
  }

  private async evaluateFlagViaApi(
    flagKey: string,
    userKey: string,
    userAttributes: Record<string, any>
  ): Promise<any> {
    try {
      const response = await fetch(
        `${this.apiUrl}/api/v1/sdk/evaluate`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            flag_key: flagKey,
            user: {
              key: userKey,
              attributes: userAttributes,
            },
          }),
        }
      );
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();
      return data.value;
    } catch (e) {
      throw e;
    }
  }

  private connectWebSocket() {
    const wsUrl = new URL(`/api/v1/sdk/ws`, this.apiUrl);
    wsUrl.searchParams.set("sdk_key", this.sdkKey);
    this.ws = new WebSocket(wsUrl.toString());

    this.ws.onopen = () => {
      console.log("WebSocket connection opened");
    };

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        const { flag_key: flagKey, value } = data;
        if (flagKey !== undefined) {
          this.flagsCache.set(flagKey, value);
          this.emit(flagKey, value);
        }
      } catch (e) {
        console.error("Error processing WebSocket message:", e);
      }
    };

    this.ws.onerror = (error) => {
      console.error("WebSocket error:", error);
    };

    this.ws.onclose = () => {
      console.log("WebSocket connection closed");
      if (!this.stopEvent) {
        // Reconnect after a delay
        setTimeout(() => this.connectWebSocket(), 5000);
      }
    };
  }

  private startPoller() {
    if (this.pollTimer !== null) return;
    this.pollTimer = window.setInterval(() => {
      this.fetchAllFlagsEvaluated();
    }, this.pollInterval);
  }

  /**
   * Disconnect WebSocket and stop polling.
   */
  disconnect() {
    this.stopEvent = true;
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    if (this.pollTimer !== null) {
      clearInterval(this.pollTimer);
      this.pollTimer = null;
    }
  }
}

// For ES modules, we also export a default factory function
export function createFlagForge(
  sdkKey: string,
  options: {
    pollInterval?: number;
    apiUrl?: string;
  } = {}
) {
  return new FlagForge(sdkKey, options);
}

export default FlagForge;
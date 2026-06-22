import * as React from "react";
import { FlagForge } from "./client";

const FlagForgeContext = React.createContext<FlagForge | null>(null);

export function FlagForgeProvider({
  sdkKey,
  children,
  pollInterval,
  apiUrl,
}: {
  sdkKey: string;
  children: React.ReactNode;
  pollInterval?: number;
  apiUrl?: string;
}) {
  const [ff] = React.useState(
    () => new FlagForge(sdkKey, { pollInterval, apiUrl })
  );

  return (
    <FlagForgeContext.Provider value={ff}>
      {children}
    </FlagForgeContext.Provider>
  );
}

export function useFlagForge() {
  const ff = React.useContext(FlagForgeContext);
  if (ff === null) {
    throw new Error(
      "useFlagForge must be used within a FlagForgeProvider"
    );
  }
  return ff;
}
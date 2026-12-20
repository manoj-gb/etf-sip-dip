import { createContext, useContext, type ReactNode } from "react";
import { motionDefaults, type MotionTokens } from "./motion";
import { useUiMotion } from "./useUiMotion";

const MotionContext = createContext<MotionTokens>(motionDefaults);

export function MotionProvider({ children }: { children: ReactNode }) {
  const tokens = useUiMotion();
  return <MotionContext.Provider value={tokens}>{children}</MotionContext.Provider>;
}

export function useMotionTokens(): MotionTokens {
  return useContext(MotionContext);
}
